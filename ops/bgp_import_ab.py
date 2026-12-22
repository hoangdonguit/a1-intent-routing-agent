"""A/B missing import policy; <=2 lab deploys, zero LLM, no grader changes."""
import sys,os,json,time,subprocess,difflib,signal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as r
import bgp_global_policy_lab as source
from a1_intent_routing import bgp_import_ab as helper
from a1_intent_routing.bgp_hybrid_eval import load_case,inventory
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.verifiers import Evidence,lab_ping_tester,diagnostic_failed
from a1_intent_routing.isolation import isolation_changes
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-import-ab-20261207-01'
CID='dev_ebgp_prefix_02'

def directed(topology,ir):
    nodes={n.name:n for n in topology.nodes};routers={d['id']:d for d in ir['devices']};rows=[]
    for link in topology.links:
        for a,b in ((link.a,link.b),(link.b,link.a)):
            if nodes[a.node].kind!='router' or nodes[b.node].kind!='router':continue
            left=routers[a.node];right=routers[b.node]
            if left['asn']==right['asn']:continue
            address=str(topology.interfaces[b].ip);peer=next(p for p in left['peers'] if p['address']==address)
            rows.append({'sender':a.node,'receiver':b.node,'peer_ip':address,'local_ip':str(topology.interfaces[a].ip),'peer_id':peer['id'],'import_policy':peer['import'],'export_policy':peer['export'],'export_definition':next((v for v in ir['policies'] if v['id']==peer['export']),None)})
    return rows

def prepare():
    if OUT.exists():raise RuntimeError('Preserve AB output')
    source.check();review=r.read(ROOT/'results/bgp-root-feedback-20261207/completed-lab-review.json')
    for path,h in review['sources_sha256'].items():
        if r.sha(ROOT/path if not Path(path).is_absolute() else Path(path))!=h:raise RuntimeError('Review evidence drift')
    s=r.read(source.OUT/'summary.json');d=Path(s['result']).parent;frame=r.read(d/'frame.json');ad=r.read(d/'admission.json');ir=r.read(d/'candidate-ir.json')
    if not r.admission.verify_snapshot(frame) or r.admission.ir_hash(ir)!=ad['candidate_sha256']:raise RuntimeError('A frame/candidate mismatch')
    parent=r.read(r.read(source.OUT/'manifest.json')['source_parent'])
    if r.admission.ir_hash(parent)!=ad['parent_sha256']:raise RuntimeError('Retained parent mismatch')
    public,topology,base,_=load_case(ROOT,CID);peers=directed(topology,ir)
    configs={p.stem:p.read_text() for p in (d/'configs').glob('*.conf')}
    if configs!=r.atomic.render(ir,base):raise RuntimeError('Candidate config/IR mismatch')
    b,changed=helper.intervene(configs,peers)
    result=r.read(s['result']);lab=next(t for t in result['reports'] if t['tool']=='lab_ping_tester')
    failed=[c for c in lab['checks'] if c['status']=='fail']
    insufficient=[]
    for key in ad['insufficient']:
        item=frame['observations'].get(key)
        insufficient.append({'entry':key,'cause':'incomplete_Batfish_report' if item is None and key=='incomplete_report:batfish_verifier' else item.get('quality') if item else 'not_matched',
            'tool':item.get('tool') if item else 'batfish_verifier','device':item.get('device') if item else None,'property':item.get('property') if item else None,'status':item.get('status') if item else None,'evidence':item.get('evidence') if item else []})
    # Existing A lacks per-neighbor accepted-route/neighbor detail capture. Reuse
    # old assertions/provenance, but redeploy A once to identify the causal link.
    OUT.mkdir();r.save(OUT/'baseline-native-failures.json',failed);r.save(OUT/'insufficient-analysis.json',insufficient)
    for variant,items in [('A',configs),('B',b)]:
        (OUT/variant/'configs').mkdir(parents=True)
        for node,text in items.items():(OUT/variant/'configs'/(node+'.conf')).write_text(text)
    diff=''.join(line for n in sorted(configs) for line in difflib.unified_diff(configs[n].splitlines(True),b[n].splitlines(True),fromfile='A/'+n+'.conf',tofile='B/'+n+'.conf'))
    (OUT/'config.diff').write_text(diff)
    r.save(OUT/'intervention.json',{'kind':'diagnostic_only_not_model_repair','only_change':'unconditional permit route-map, inbound missing bindings only','changed_peers':changed,'peer_count':len(peers),'no_match_or_set':True})
    # Inventory old raw command coverage rather than silently assuming evidence.
    rawdir=Path(frame['result']).parent;commands=[r.read(p).get('argv',[]) for p in rawdir.rglob('*-command.json')]
    queries=['show bgp ipv4 unicast neighbors '+p['peer_ip']+' routes json' for p in peers]
    reuse={'config_exact':True,'original_report':s['result'],'original_Batfish_status':'environment_error','native_assertions_reused':True,'accepted_route_queries_present':sum(any(q in cmd for cmd in commands) for q in queries),'causal_A_reused':False,'reason':'Need paired per-peer accepted routes and neighbor detail, missing from original evidence; redeploy A and B once each'}
    r.save(OUT/'A-reuse-audit.json',reuse)
    paths=[Path(__file__),ROOT/'ops/run_bgp_import_ab.sh',ROOT/'src/a1_intent_routing/bgp_import_ab.py',ROOT/'tests/test_bgp_import_ab.py',source.OUT/'manifest.json',source.OUT/'summary.json',Path(s['result']),d/'frame.json',d/'admission.json',d/'candidate-ir.json',*map(Path,frame['files'])]
    paths += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'scripts/six_lab.py',ROOT/'scripts/lab.py',ROOT/'topologies/sixrouter.json',ROOT/'labs/sixrouter/images.lock.json']
    paths += [p for p in OUT.rglob('*') if p.is_file()]
    manifest={'version':helper.VERSION,'scope':'native-only causal AB,not acceptance or model repair','model_calls':0,'max_deploys':2,'variants':['A','B'],'peers':peers,'original_candidate_ir_sha256':ad['candidate_sha256'],'controller_parent_ir_sha256':ad['parent_sha256'],'native_timeout_seconds':60,'baseline_fail_ids':[helper.check_id(c) for c in failed],'Batfish':{'A_existing':'environment_error','A_new':'not_run','B':'not_run','coverage_guard':'unchanged'},'files':{str(p):r.sha(p) for p in paths if p.is_file()}}
    r.save(OUT/'manifest.json',manifest);(OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n')
    print('AB prepared: A and B at most one deploy each;14 missing IN bindings;0 model calls')

def check():
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest changed')
    m=r.read(OUT/'manifest.json')
    for path,h in m['files'].items():
        if r.sha(Path(path))!=h:raise RuntimeError('Frozen AB input changed:'+path)
    return m

def capture(variant,peers,topology):
    ev=Evidence(OUT/variant/'peer-evidence',lab_name='a1-sixrouter');data={'routers':{},'peers':[]}
    def cli(node,cmd):
        result=ev.dexec(node,'vtysh','-c',cmd,check=False);item={'file':ev.last,'valid':False}
        if not diagnostic_failed(result):
            try:item.update(valid=True,raw=json.loads(result.stdout))
            except ValueError:item['error']='non-JSON CLI response'
        else:item['error']='FRR command failure'
        return item
    for node in (n.name for n in topology.nodes if n.kind=='router'):
        raw=ev.dexec(node,'vtysh','-c','show running-config',check=False);valid=not diagnostic_failed(raw) and 'Current configuration:' in raw.stdout
        data['routers'][node]={'running_config':{'file':ev.last,'valid':valid,'text':raw.stdout},'summary':cli(node,'show bgp ipv4 unicast summary json'),'bgp_rib':cli(node,'show bgp ipv4 unicast json'),'main_rib':cli(node,'show ip route json'),'prefix_detail':{p:cli(node,'show bgp ipv4 unicast '+p+' json') for p in helper.PREFIXES}}
    for peer in peers:
        node=peer['sender'];ip=peer['peer_ip'];row=dict(peer)
        row['detail']=cli(node,'show bgp ipv4 unicast neighbors '+ip+' json')
        detail=row['detail'].get('raw',{}).get(ip,{}) if isinstance(row['detail'].get('raw'),dict) else {}
        row['detail']['shape_valid']=isinstance(detail,dict) and ('bgpState' in detail or 'state' in detail) and 'remoteAs' in detail
        row['advertised']=cli(node,'show bgp ipv4 unicast neighbors '+ip+' advertised-routes json')
        row['accepted']=cli(node,'show bgp ipv4 unicast neighbors '+ip+' routes json')
        for kind in ('advertised','accepted'):
            try:
                if not row[kind]['valid']:raise ValueError(row[kind].get('error','CLI failed'))
                row[kind]['prefixes']=sorted(helper.route_map(row[kind]['raw'],kind=='advertised'))
                row[kind]['shape_valid']=True
            except ValueError as exc:row[kind].update(shape_valid=False,error=str(exc))
        data['peers'].append(row)
    r.save(OUT/variant/'peer-observations.json',data);return data

def native(variant,public,topology,directory):
    raw=r.read(directory/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
    result=lab_ping_tester(oracle,topology,Evidence(OUT/variant/'lab',lab_name='a1-sixrouter'),timeout=60,bgp_spec=public['specification']['bgp'],prefix_checks=raw.get('prefix_checks',[])).to_dict();index=-1
    for c in result['checks']:
        if c['property'].endswith('.reachability'):index+=1;c['property_id']=f'traffic:{index}:reachability'
        elif c['property'].endswith('.path'):c['property_id']=f'traffic:{index}:path'
        elif c['property'].startswith('prefix:'):c['property_id']=str(c['device'])+':'+c['property']
    r.save(OUT/variant/'native-report.json',result);return result

def summarize(m,variants,restore):
    rows=[];assertions=[]
    for variant,data in variants.items():
        report=r.read(OUT/variant/'native-report.json')
        byid={helper.check_id(c):c for c in report['checks']}
        assertions.append({'variant':variant,'native_status':report['status'],'baseline13':[{'id':key,'status':byid.get(key,{}).get('status','missing'),'evidence':byid.get(key,{}).get('evidence',[])} for key in m['baseline_fail_ids']],
            'all_failed_ids':[helper.check_id(c) for c in report['checks'] if c['status']!='pass'],'report':str(OUT/variant/'native-report.json')})
    for peer in m['peers']:
        for prefix in helper.PREFIXES:
            values={}
            for variant,data in variants.items():
                send=next(p for p in data['peers'] if p['sender']==peer['sender'] and p['receiver']==peer['receiver'])
                recv=next(p for p in data['peers'] if p['sender']==peer['receiver'] and p['receiver']==peer['sender'])
                router=data['routers'][peer['receiver']];sr=data['routers'][peer['sender']]
                session=sr['summary'].get('raw',{}).get('peers',{}).get(peer['peer_ip'],{}).get('state')
                receiver_session=router['summary'].get('raw',{}).get('peers',{}).get(peer['local_ip'],{}).get('state')
                actual_in=router['running_config']['text'];in_maps=__import__('re').findall(r'^\s*neighbor\s+'+__import__('re').escape(peer['local_ip'])+r'\s+route-map\s+(\S+)\s+in\s*$',actual_in,__import__('re').M)
                manipulation=router['running_config']['valid'] and in_maps==([] if variant=='A' else [helper.MAP])
                advertised=send['advertised'];accepted=recv['accepted']
                quality=send['detail'].get('shape_valid',False) and recv['detail'].get('shape_valid',False) and advertised.get('shape_valid',False) and accepted.get('shape_valid',False) and session=='Established' and receiver_session=='Established' and manipulation
                out_maps=__import__('re').findall(r'^\s*neighbor\s+'+__import__('re').escape(peer['peer_ip'])+r'\s+route-map\s+(\S+)\s+out\s*$',sr['running_config']['text'],__import__('re').M)
                definition=peer.get('export_definition');policy_action=None
                if definition and out_maps==['IR_'+peer['export_policy']]:
                    policy_action=next((v['action'] for v in definition['rules'] if v['prefix']==prefix),definition['default'])
                bgp=router['bgp_rib'].get('raw',{}).get('routes',{}).get(prefix)
                main=router['main_rib'].get('raw',{}).get(prefix)
                detail=router['prefix_detail'][prefix];paths=detail.get('raw',{}).get('paths',bgp if isinstance(bgp,list) else [])
                source_info=[]
                for path in paths if isinstance(paths,list) else []:
                    marker=path.get('peerId') or path.get('peer',{}).get('peerId') if isinstance(path,dict) else None
                    source_info.append({'peer_marker':marker,'learned_from_this_peer':marker==peer['local_ip'] if marker is not None else None,'local_marker':marker=='0.0.0.0' if marker is not None else None,'selected':path.get('bestpath') if isinstance(path,dict) else None})
                values[variant]={'quality':bool(quality),'sender_state':session,'receiver_state':receiver_session,'receiver_IN_maps':in_maps,
                    'sent':prefix in advertised.get('prefixes',[]),'accepted':prefix in accepted.get('prefixes',[]),
                    'sender_bgp_rib_contains':prefix in sr['bgp_rib'].get('raw',{}).get('routes',{}),
                    'receiver_declares_local_network':bool(__import__('re').search(r'^\s*network\s+'+__import__('re').escape(prefix)+r'\s*$',actual_in,__import__('re').M)),
                    'sender_OUT_maps':out_maps,'configured_OUT_exact_prefix_action_explanation_only':policy_action,'receiver_bgp_paths':source_info,'receiver_bgp_rib':bgp,'receiver_main_rib':main,
                    'evidence':{'sender_advertised':advertised['file'],'receiver_accepted':accepted['file'],'sender_neighbor':send['detail']['file'],'receiver_neighbor':recv['detail']['file'],'sender_running':sr['running_config']['file'],'receiver_running':router['running_config']['file'],'receiver_bgp':router['bgp_rib']['file'],'receiver_main':router['main_rib']['file'],'receiver_prefix_detail':detail['file']}}
            verdict=helper.conclusion(values['A'],values['B']) if 'A' in values and 'B' in values else 'incomplete_AB'
            if verdict=='blocked_before_IN_effect_not_identified':
                for variant,value in values.items():
                    if not value['sent']:value['earliest_observed_block']='prefix_absent_sender_BGP_RIB' if not value['sender_bgp_rib_contains'] else 'configured_OUT_denies_exact_prefix' if value.get('configured_OUT_exact_prefix_action_explanation_only')=='deny' else 'sender_has_BGP_prefix_but_did_not_advertise;inspect_recorded_OUT_binding_and_neighbor'
            rows.append({'sender':peer['sender'],'receiver':peer['receiver'],'prefix':prefix,'conclusion':verdict,'variants':values})
    h2=[]
    for variant,data in variants.items():
        bgp=data['routers']['R4']['bgp_rib'];main=data['routers']['R4']['main_rib']
        h2.append({'variant':variant,'source':'R4','prefix':helper.PREFIXES[1],'bgp_rib':bgp.get('raw',{}).get('routes',{}).get(helper.PREFIXES[1]),'main_rib':main.get('raw',{}).get(helper.PREFIXES[1]),'evidence':[bgp['file'],main['file']]})
    leaks=[{'sender':row['sender'],'receiver':row['receiver'],'evidence':row['variants']['B']['evidence']['sender_advertised']} for row in rows if row['prefix']==helper.PREFIXES[1] and row.get('variants',{}).get('B',{}).get('sent')]
    r.save(OUT/'peer-prefix-table.json',rows)
    lines=['| Sender → receiver | Prefix | A sent/accepted | B sent/accepted | Conclusion |','|---|---|---|---|---|']
    for row in rows:
        def val(v):
            x=row['variants'].get(v,{})
            return ('?' if not x.get('quality') else str(int(x['sent']))+'/'+str(int(x['accepted'])))
        lines.append('| '+row['sender']+' → '+row['receiver']+' | '+row['prefix']+' | '+val('A')+' | '+val('B')+' | '+row['conclusion']+' |')
    (OUT/'peer-prefix-table.md').write_text('\n'.join(lines)+'\n')
    summary={'scope':m['scope'],'model_calls':0,'deploys_started':r.read(OUT/'run-state.json')['deploys_started'],'native_assertions':assertions,'H2_source':h2,'H2_export_violations_B':leaks,'H2_B_valid_directions':sum(row['variants'].get('B',{}).get('quality',False) for row in rows if row['prefix']==helper.PREFIXES[1]),'H2_B_total_directions':14,'AB_table':str(OUT/'peer-prefix-table.json'),'config_diff':str(OUT/'config.diff'),'restore':restore,'Batfish':m['Batfish'],'full_acceptance':'not_evaluated;native diagnostic only','native_failure_evidence':{variant:[c for c in r.read(OUT/variant/'native-report.json')['checks'] if c['status']!='pass'] for variant in variants},'learned_but_not_installed_in_B':[{'sender':row['sender'],'receiver':row['receiver'],'prefix':row['prefix'],'evidence':row['variants']['B']['evidence']} for row in rows if row['variants'].get('B',{}).get('accepted') and not row['variants']['B'].get('receiver_main_rib')], 'next_model_objects':'Use actual retained controller parent, not diagnostic B. Present binding import/export at both ends of an observed peer, referenced shared policies, sender origin/RIB, receiver accepted/BGP/main RIB and both H1/H3 directions together. Attach identified AB rows and unchanged OUT evidence; never include diagnostic permit-map as model solution.'}
    r.save(OUT/'summary.json',summary);return summary

def run():
    m=check()
    if os.geteuid()!=0:raise RuntimeError('Terminal sudo required')
    with acquire(ROOT):
        if (OUT/'run-state.json').exists():raise RuntimeError('AB already started;preserve evidence,no hidden retry')
        state={'deploys_started':0,'variants':{},'status':'running'};r.save(OUT/'run-state.json',state)
        stopped=[False]
        for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *args:stopped.__setitem__(0,True))
        public,topology,base,directory=load_case(ROOT,CID);variants={};error=None
        restore={'status':'pending','scope':'destroy sixrouter; leave project labs stopped, no third deploy'}
        try:
            Evidence(OUT/'lifecycle').run([sys.executable,str(ROOT/'scripts/lab.py'),'destroy'],timeout=180)
            for variant in m['variants']:
                if stopped[0]:break
                if state['deploys_started']>=2:raise RuntimeError('Two-deploy ceiling')
                before=inventory();ev=Evidence(OUT/variant/'lifecycle')
                state['deploys_started']+=1;r.save(OUT/'run-state.json',state)
                ev.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'reset','--configs',str(OUT/variant/'configs')],timeout=600)
                after=inventory();iso=isolation_changes(before,after);fresh=len(after['own'])==len(topology.nodes) and not set(before['own']).intersection(after['own'])
                r.save(OUT/variant/'isolation.json',dict(iso,fresh_container_ids=fresh))
                if not iso['other_resources_unchanged'] or not fresh:raise RuntimeError('Clean isolation failed')
                native(variant,public,topology,directory)
                variants[variant]=capture(variant,m['peers'],topology)
                state['variants'][variant]='captured';r.save(OUT/'run-state.json',state)
        except Exception as exc:error=str(exc)
        finally:
            try:
                ev=Evidence(OUT/'restore');ev.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],timeout=180)
                active=subprocess.check_output(['docker','ps','--format','{{.Names}}'],text=True,timeout=15).splitlines()
                if any(n.startswith(('clab-a1-sixrouter-','clab-a1-triangle3-')) for n in active):raise RuntimeError('Project lab still active')
                restore['status']='pass'
            except Exception as exc:restore.update(status='environment_error',error=str(exc))
            state.update(status='complete' if len(variants)==2 and not error else 'partial_or_blocked',error=error,restore=restore);r.save(OUT/'run-state.json',state)
            try:s=summarize(m,variants,restore);s['workflow_status']=state['status'];s['error']=error;r.save(OUT/'summary.json',s)
            except Exception as exc:r.save(OUT/'summary.json',{'status':'summary_error','error':str(exc),'workflow_error':error,'restore':restore,'model_calls':0,'deploys_started':state['deploys_started']})
        print('AB',state['status'],'restore',restore['status'],'summary',OUT/'summary.json')

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('AB hashes verified;max2deploys;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
