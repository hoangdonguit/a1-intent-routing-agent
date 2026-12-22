"""Public-input controller, fixed parity, optional verified calibration reuse."""
import argparse
from copy import deepcopy
from collections import Counter
from pathlib import Path
import json,os,signal,subprocess,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),str(ROOT/'ops')]
import run_dev_hybrid as common
from a1_intent_routing import unified_bgp_inline_v6 as profile
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.bgp_plan import unique_json,semantic_digest,digest
from a1_intent_routing.bgp_public_precheck_v3 import audit,PROFILE
from a1_intent_routing.ollama_client import metric_snapshot,LocalAPIError
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.verifiers import syntax_checker,Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.one_pass import parse_configs
from a1_intent_routing.recipes import recipe_request
from benchmark_faults import mutate
from jsonschema.exceptions import ValidationError
OUT=ROOT/'runs/unified-dev-inline-v6-20261205-01'
read,save,sha=common.read,common.save,common.sha


def settings():
    value=read(ROOT/'configs/experiment-v2.json');value['model'].update(tag=profile.MODEL,digest=profile.MODEL_DIGEST)
    value.update(options=deepcopy(profile.OPTIONS),keep_alive='30m',think=False,generation_timeout_seconds=1800)
    return value


def initial(cid):
    public,_,_,_=common.load_public(ROOT,cid,'dev')
    if public['task_group']=='ebgp_prefix':return profile.initial(ROOT,cid,settings())
    return recipe_request(ROOT,cid,'dev','vietnamese',settings())[2]


def checked(frozen=False):
    p=read(OUT/'manifest.json')
    if sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for name,h in p['files'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('Frozen method/input changed: '+name)
    if frozen:
        f=read(OUT/'freeze.json')
        if f['manifest_sha256']!=sha(OUT/'manifest.json'):raise RuntimeError('Freeze mismatch')
        for name,h in f['evidence_sha256'].items():
            if sha(Path(name))!=h:raise RuntimeError('Calibration evidence changed: '+name)
    return p


def guard_controls(entries):
    from bgp_plan_controls import positive
    rows=[]
    for entry in entries:
        public,_,topology,_=common.load_public(ROOT,entry['case_id'],'dev')
        if public['task_group']!='ebgp_prefix':continue
        good=positive(public,topology)
        variants=[('positive',good,'pass')]
        for name in ('all-deny','missing-peer','missing-origins','wrong-asn'):
            p=deepcopy(good)
            if name=='all-deny':
                for policy in p['policies']:policy.update(rules=[],default='deny')
            elif name=='missing-peer':p['devices'][0]['peers'].pop()
            elif name=='wrong-asn':p['devices'][0]['asn']+=1
            else:
                for node in p['devices']:node['originate']=[]
            variants.append((name,p,'fail'))
        for name,p,expected in variants:
            before=digest(p);result=audit(p,public,topology,profile=PROFILE)
            if result['status']!=expected or digest(p)!=before:raise RuntimeError('Public guard control failed')
            rows.append({'case_id':entry['case_id'],'control':name,'expected':expected,'status':result['status']})
    return rows


def prepare(args):
    if OUT.exists():raise RuntimeError('Preserve existing output')
    entries=common.cases()
    if not args.all_dev:entries=[e for e in entries if e['case_id'] in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02')]
    requests={e['case_id']:initial(e['case_id']) for e in entries};guard=ContextGuard(ROOT)
    contexts={cid:guard.measure(p) for cid,p in requests.items()}
    if not all(c['within_budget'] for c in contexts.values()):raise RuntimeError('Initial context overflow')
    controls=guard_controls(entries)
    OUT.mkdir();(OUT/'initial').mkdir()
    for cid,p in requests.items():save(OUT/'initial'/(cid+'.json'),p)
    save(OUT/'guard-controls.json',controls)
    files=common.source_hashes()
    paths=[Path(__file__),ROOT/'src/a1_intent_routing/unified_bgp_inline_v6.py',ROOT/'prompts/unified-bgp-inline-v3.txt',
           ROOT/'ops/run_unified_dev_inline_v6.sh',ROOT/'ops/bgp_plan_controls.py',ROOT/'tests/test_unified_inline_v6_runner.py']
    paths += list((OUT/'initial').glob('*.json'))+[OUT/'guard-controls.json']
    files.update({str(p.relative_to(ROOT)):sha(p) for p in paths})
    save(OUT/'manifest.json',{'version':profile.VERSION,'scope':'dev only; full initial synthesis from public data; no historical model parent',
        'cases':entries,'repeats':args.repeats,'methods':['B1','A1','A2'],'trajectories':len(entries)*args.repeats*3,
        'max_calls':len(entries)*args.repeats*13,'max_repairs':5,'model':profile.MODEL,'model_digest':profile.MODEL_DIGEST,
        'options':profile.OPTIONS,'files':files,'contexts':contexts,'guard_controls':len(controls),
        'feedback':'A1 literal FAIL, A2 bounded root/object observations; identical full peer-local plan schema for both',
        'stop':'pass, semantic/raw recurrence, max5repairs, context guard; unknown infrastructure stops session',
        'grader':'unchanged mandatory tools plus calibrated public necessary precheck; no default parser projection',
        'transport':{'stream':True,'generation_deadline_seconds':1800,'idle_timeout_seconds':60,'partial_events_saved':True,'interruption':'E terminal; retain partial, never retry'},'milestones':'observed rounds only, missing null'})
    (OUT/'manifest.sha256').write_text(sha(OUT/'manifest.json')+'\n')
    save(OUT/'state.json',{'trajectories':{},'calibration':{},'restore':{'status':'not_run'}})
    print('Prepared',len(entries)*args.repeats*3,'trajectories; max',len(entries)*args.repeats*13,'calls;0generation')


def reuse_calibration(source):
    p=checked();old=read(source/'manifest.json');f=read(source/'freeze.json');prior=read(source/'state.json')
    if sha(source/'manifest.json')!=(source/'manifest.sha256').read_text().strip() or f['manifest_sha256']!=sha(source/'manifest.json'):
        raise RuntimeError('Prior manifest mismatch')
    for name,h in old['files'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('Prior calibrated source changed: '+name)
    for name,h in f['evidence_sha256'].items():
        if sha(Path(name))!=h:raise RuntimeError('Prior evidence changed')
    if old['cases']!=p['cases']:raise RuntimeError('Different calibration scope')
    from a1_intent_routing import unified_bgp_inline as codec
    if profile.materialize is not codec.materialize or profile.schema is not codec.schema:
        raise RuntimeError('Calibration reuse requires identical codec')
    state=read(OUT/'state.json');evidence={}
    for key,row in prior['calibration'].items():
        if not row['assertion_pass'] or not row['target_detected']:raise RuntimeError('Prior calibration not passed')
        state['calibration'][key]=dict(row,reused_from=str(source))
        for path in (source/'calibration'/key).rglob('*'):
            if path.is_file():evidence[str(path)]=sha(path)
    save(OUT/'reuse.json',{'source':str(source),'evidence_sha256':evidence,
        'scope':'identical v3 schema/renderer/grader controls; model settings and feedback effectiveness not calibrated here'})
    save(OUT/'state.json',state);print('Reused',len(state['calibration']),'exact v3 controls;0generation/0lab')


def freeze():
    p=checked();state=read(OUT/'state.json')
    if state.get('inflight') or len(state['calibration'])!=len(p['cases'])*4 or not all(r['assertion_pass'] for r in state['calibration'].values()):
        raise RuntimeError('Require all selected independent reference/fault controls')
    if state['restore']['status']=='environment_error':raise RuntimeError('Restore failed')
    evidence={str(q):sha(q) for q in (OUT/'calibration').rglob('*') if q.is_file()} if (OUT/'calibration').exists() else {}
    if (OUT/'reuse.json').exists():evidence.update(read(OUT/'reuse.json')['evidence_sha256']);evidence[str(OUT/'reuse.json')]=sha(OUT/'reuse.json')
    if (OUT/'freeze.json').exists():checked(True);return
    save(OUT/'freeze.json',{'manifest_sha256':sha(OUT/'manifest.json'),'evidence_sha256':evidence})
    print('Method frozen; fresh operational health checks required at run startup')


def evaluate(cid,configs,out):
    ir=Path(configs).parent/'ir.json'
    if ir.exists():
        public,_,topology,base=common.load_public(ROOT,cid,'dev');plan=read(ir);pre=audit(plan,public,topology,profile=PROFILE)
        if pre['status']!='pass':
            out=Path(out);out.mkdir();paths={n:Path(configs)/(n+'.conf') for n in base}
            syntax=syntax_checker(paths,topology,read(ROOT/'labs/sixrouter/images.lock.json'),Evidence(out/'syntax')).to_dict();reports=[syntax]
            if syntax['status']=='pass':reports.append(check_protocols(topology,paths,public['specification']['allowed_protocols'],fixed_asns=public['specification']['bgp']['asns']))
            if all(r['status']=='pass' for r in reports):reports.append(pre)
            result={'status':'environment_error' if any(r['status']=='environment_error' for r in reports) else 'fail',
                'reports':reports,'errors':[dict(e,tool=r['tool']) for r in reports for e in r.get('errors',[])],
                'gate':'necessary_precheck_or_syntax','full_verified_pass':False}
            save(out/'result.json',result);return result
    return common.evaluate(cid,configs,out)


def restore(session,state):
    try:
        with (session/'restore.log').open('x') as log:
            for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
        state['restore']={'status':'pass','session':str(session)}
    except Exception as exc:state['restore']={'status':'environment_error','error':str(exc)}
    save(OUT/'state.json',state)


def calibrate(state):
    from bgp_plan_controls import positive
    p=checked()
    for entry in p['cases']:
        cid=entry['case_id'];public,_,topology,base=common.load_public(ROOT,cid,'dev')
        good=profile.view(positive(public,topology))
        for kind in ('reference','leak','wrong-asn','missing-peer'):
            key=cid+'--'+kind
            if key in state['calibration']:continue
            if (OUT/'STOP').exists():return
            wire=deepcopy(good)
            if kind=='leak':
                for node in wire['devices']:
                    for peer in node['peers']:peer['export_policy']={'rules':[],'default':'deny' if cid.endswith('01') else 'permit'}
            elif kind=='wrong-asn':wire['devices'][0]['asn']+=1
            elif kind=='missing-peer':wire['devices'][0]['peers'].pop()
            d=OUT/'calibration'/key;d.mkdir(parents=True)
            candidate,configs=profile.materialize(wire,base,base)
            save(d/'wire.json',wire);save(d/'ir.json',candidate);(d/'configs').mkdir()
            for node,text in configs.items():(d/'configs'/(node+'.conf')).write_text(text)
            state['inflight']=key;save(OUT/'state.json',state)
            result=evaluate(cid,d/'configs',d/'evaluation')
            failures=[e for report in result.get('reports',[]) for e in report.get('checks',[])
                      if e.get('status')=='fail'] + result.get('errors',[])
            target = ('all_export_blocked:' if cid.endswith('01') else 'export_policy:') if kind=='leak' else (
                'fixed_asn' if kind=='wrong-asn' else 'required_peer:')
            detected=kind=='reference' or any(str(e.get('property','')).startswith(target) for e in failures)
            if kind=='wrong-asn':
                detected=detected or any(e.get('property')=='allowed_protocols' and
                    isinstance(e.get('observed'),list) and any(isinstance(v,dict) and v.get('property')=='fixed_asn'
                    for v in e['observed']) for e in failures)
            ok=result['status']==('pass' if kind=='reference' else 'fail') and detected
            state['calibration'][key]={'status':result['status'],'assertion_pass':ok,'target_detected':detected,'result':str(d/'evaluation/result.json')}
            state.pop('inflight');save(OUT/'state.json',state);print(key,result['status'],ok,flush=True)
            if not ok:raise RuntimeError('Calibration failure retained')


def verify_model(client):
    version,_=client.request('/api/version');tags,_=client.request('/api/tags')
    model=next((m for m in tags['models'] if m['name']==profile.MODEL),None)
    if version['version']!='0.40.16' or not model or model['digest'].removeprefix('sha256:')!=profile.MODEL_DIGEST:
        raise RuntimeError('Pinned service/model mismatch')


def trials(state,limit):
    p=checked(True);client=StreamingClient(stop_file=OUT/'STOP');verify_model(client);guard=ContextGuard(ROOT);calls=0
    for entry in p['cases']:
        cid=entry['case_id'];public,_,topology,base=common.load_public(ROOT,cid,'dev');bgp=public['task_group']=='ebgp_prefix'
        for repeat in range(p['repeats']):
            for method in p['methods']:
                key=f'{cid}--{method}--{repeat}'
                t=state['trajectories'].setdefault(key,{'records':[],'terminal':None,'current_ir':None})
                while not t['terminal']:
                    if calls>=limit or (OUT/'STOP').exists():return
                    records=t['records'];index=len(records);initial_request=read(OUT/'initial'/(cid+'.json'))
                    parent=read(t['current_ir']) if t['current_ir'] else None
                    try:
                        if not records:payload=initial_request;measured=guard.measure(payload)
                        else:
                            previous=Path(records[-1]['directory']);last=read(previous/'raw-response.json')['message']['content']
                            payload,measured=profile.repair_request(initial_request,method,parent,last,read(previous/'result.json'),guard,set(base),bgp)
                        if not measured['within_budget']:raise ValueError('Initial context overflow')
                    except ValueError as exc:
                        t.update(terminal='context_overflow_before_call',status='environment_error',error=str(exc));save(OUT/'state.json',state);return
                    target=OUT/'trials'/key/('round-'+str(index));target.mkdir(parents=True)
                    save(target/'payload.json',payload);save(target/'context.json',measured)
                    state['inflight']={'trajectory':key,'round':index,'directory':str(target)};save(OUT/'state.json',state)
                    try:
                        response,seconds=client.chat_once(payload,1800,target/'raw-response.json');calls+=1
                    except LocalAPIError as exc:
                        metrics,missing=metric_snapshot({})
                        interrupted={'round':index,'directory':str(target),'status':'environment_error',
                            'metrics':metrics,'metrics_unavailable':missing,'http_seconds':None,
                            'messages_hash':digest(payload['messages']),'options_hash':digest(payload['options']),
                            'raw_ir_schema_valid':None,'materialization_valid':False,'syntax_status':None,
                            'generation_interrupted':True,'partial_events':str(target/'raw-response.ndjson')}
                        save(target/'result.json',{'status':'environment_error','gate':'generation_interrupted',
                            'reports':[],'errors':[{'tool':'generation_transport','observed':str(exc)}]})
                        records.append(interrupted);t.update(status='environment_error',terminal='generation_interrupted')
                        state.pop('inflight');save(target/'record.json',interrupted);save(OUT/'state.json',state)
                        print(key,index,'environment_error generation_interrupted; partial retained, no retry',flush=True)
                        return
                    metrics,missing=metric_snapshot(response);loaded,_=client.request('/api/ps');save(target/'loaded-model.json',loaded)
                    if response.get('prompt_eval_count')!=measured['prompt_tokens'] or not any(m.get('digest','').removeprefix('sha256:')==profile.MODEL_DIGEST and m.get('context_length')==profile.OPTIONS['num_ctx'] for m in loaded.get('models',[])):
                        raise RuntimeError('Counter/model/context mismatch; raw response retained for audit')
                    row={'round':index,'directory':str(target),'metrics':metrics,'metrics_unavailable':missing,'http_seconds':seconds,
                         'messages_hash':digest(payload['messages']),'options_hash':digest(payload['options']),
                         'raw_ir_schema_valid':None,'materialization_valid':False,'tool_seconds':0}
                    candidate=None;configs=None;wire=None
                    started=time.monotonic()
                    try:
                        if response.get('done') is not True or response.get('done_reason')!='stop':raise ValueError('Incomplete model output')
                        if bgp:
                            from jsonschema import Draft202012Validator
                            wire=unique_json(response['message']['content'])
                            Draft202012Validator(profile.schema(base,index>0)).validate(wire);row['raw_ir_schema_valid']=True
                            candidate,configs=profile.materialize(wire,base,base,parent,index>0);save(target/'ir.json',candidate)
                            t['current_ir']=str(target/'ir.json')
                        else:configs=parse_configs(response,base)
                        row['materialization_valid']=True
                    except (ValueError,KeyError,TypeError,ValidationError) as exc:
                        if bgp and row['raw_ir_schema_valid'] is None:row['raw_ir_schema_valid']=False
                        result={'status':'fail','reports':[],'errors':profile.validation_errors(exc,wire)}
                    else:
                        (target/'configs').mkdir()
                        for node,text in configs.items():(target/'configs'/(node+'.conf')).write_text(text)
                        row['candidate_hash']=semantic_digest(candidate) if bgp else digest(configs)
                        prior=next((r for r in records if r.get('candidate_hash')==row['candidate_hash']),None)
                        if prior:
                            result=read(Path(prior['directory'])/'result.json')
                            row.update(reused_failure_from=prior['directory'],verification_skipped='identical model decisions; do not retry to select a favorable verdict')
                        else:
                            result=evaluate(cid,target/'configs',target/'evaluation');row['tool_seconds']=time.monotonic()-started
                        if bgp and result['status']=='environment_error':
                            from a1_intent_routing.bgp_origin_witness import build_witness
                            try:
                                witness=build_witness(candidate,topology,result);save(target/'coverage-witness.json',witness)
                                result=dict(result,repairable_coverage=True)
                            except (ValueError,KeyError,TypeError):pass
                    raw=response.get('message',{}).get('content','');row['wire_hash']=digest(wire) if wire is not None else digest(raw)
                    repeated=any((row.get('candidate_hash') is not None and r.get('candidate_hash')==row['candidate_hash']) or r.get('wire_hash')==row['wire_hash'] for r in records)
                    save(target/'result.json',result);row.update(status=result['status'],repeated=repeated)
                    row['syntax_status']=next((x['status'] for x in result.get('reports',[]) if x['tool']=='syntax_checker'),None)
                    records.append(row);t['status']=result['status'];t['terminal']=profile.stop(method,index,result,repeated)
                    state.pop('inflight');save(target/'record.json',row);save(OUT/'state.json',state)
                    print(key,index,result['status'],t['terminal'],flush=True)
                    if result['status']=='environment_error' and not result.get('repairable_coverage'):return


def report():
    p=checked();s=read(OUT/'state.json');rows=[]
    for key,t in s['trajectories'].items():
        cid,method,repeat=key.split('--');records=t['records']
        rows.append({'case_id':cid,'method':method,'repeat':int(repeat),'terminal':t['terminal'],
          'status':t.get('status'),'calls_observed':len(records),'repairs_observed':max(0,len(records)-1),
          'milestones':{str(i):next((r['status'] for r in records if r['round']==i),None) for i in (1,3,5)}})
    counts=Counter(r['status'] for r in rows if r['terminal'])
    value={'version':profile.VERSION,'planned':p['trajectories'],'completed':sum(bool(r['terminal']) for r in rows),
        'counts':dict(counts),'records':rows,'calls_observed':sum(len(t['records']) for t in s['trajectories'].values()),
        'scope':p['scope'],'primary_updated':False,'restore':s['restore']}
    save(OUT/'summary.json',value);print(json.dumps({k:value[k] for k in ('planned','completed','counts','calls_observed','restore')},ensure_ascii=False,indent=2))


def main():
    global OUT
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('action',choices=['prepare','check','reuse-calibration','calibrate','freeze','run','resume','stop','status','report'])
    parser.add_argument('--out',type=Path,default=OUT);parser.add_argument('--source',type=Path)
    parser.add_argument('--all-dev',action='store_true');parser.add_argument('--repeats',type=int,choices=[1,3],default=1)
    parser.add_argument('--max-calls',type=int)
    args=parser.parse_args();OUT=args.out.resolve()
    if args.action=='prepare':return prepare(args)
    if args.action=='stop':(OUT/'STOP').touch();print('Stop requested; finish candidate and restore.');return
    if args.action=='status':
        state=read(OUT/'state.json');active=False
        try:
            with acquire(ROOT):pass
        except RuntimeError:active=True
        print(json.dumps(dict(state,active_project_lock=active,safe_to_power_off=not active and not state.get('inflight') and state['restore']['status']=='pass'),ensure_ascii=False,indent=2));return
    if args.action=='reuse-calibration':
        if not args.source:parser.error('--source required')
        return reuse_calibration(args.source.resolve())
    if args.action=='freeze':return freeze()
    if args.action=='check':checked((OUT/'freeze.json').exists());print('Unified public-input method hashes verified;0generation');return
    if args.action=='report':return report()
    p=checked(args.action!='calibrate')
    if os.geteuid()!=0:raise RuntimeError('Use terminal sudo for real lab')
    with acquire(ROOT):
        state=read(OUT/'state.json')
        if state.get('inflight'):raise RuntimeError('Interrupted operation retained; audit before resume, no hidden retry')
        if state['restore']['status']=='environment_error':raise RuntimeError('Review failed restore')
        if args.action=='resume':(OUT/'STOP').unlink(missing_ok=True)
        for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *unused:(OUT/'STOP').touch())
        session=OUT/('session-'+str(time.time_ns()));session.mkdir();state['restore']={'status':'pending','session':str(session)};save(OUT/'state.json',state)
        try:
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
            if args.action=='calibrate':calibrate(state)
            else:
                remaining=p['max_calls']-sum(len(t['records']) for t in state['trajectories'].values())
                limit=min(args.max_calls or remaining,remaining)
                if limit>0:trials(state,limit)
        finally:restore(session,state)
    report()


if __name__=='__main__':main()
