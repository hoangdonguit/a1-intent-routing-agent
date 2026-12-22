"""One-parent paired dev pilot, atomic patches and evidence-based admission.

Offline replay/calibration precedes any generation. Default pilot uses one
predeclared historical calibration parent, two branches, at most 2 proposals
per branch (4 calls total, hard global ceiling 8). Never writes primary runs.
"""
import argparse,json,os,signal,subprocess,sys,time
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops'),str(ROOT/'scripts')]
import unified_dev_inline_v6 as legacy
from a1_intent_routing import bgp_patch_acceptance as admission,bgp_object_transaction as atomic,bgp_object_7b as model
from a1_intent_routing import single_policy_update as single
from a1_intent_routing.bgp_plan import unique_json,PlanError
from a1_intent_routing.bgp_hybrid_eval import evaluate
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from finish_bgp_7b_pair import CorrectedGuard
CID='dev_ebgp_prefix_02'
OUT=ROOT/'runs/patch-contract-study-20261206-08'
PARENT=ROOT/'runs/unified-dev-inline-20261201-02/calibration/dev_ebgp_prefix_02--leak'
SUCCESS=ROOT/'runs/bgp02-one-policy-4b-20261125-01'
SUCCESS_NATIVE=ROOT/'runs/bgp02-one-policy-native-20261125-01'
GRADERS=['src/a1_intent_routing/'+s+'.py' for s in ('verifiers','batfish','evaluation','bgp_export','bgp_hybrid_eval')]
read,sha=legacy.read,legacy.sha

def save(path,value):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    legacy.save(path,value)


def public_data():return legacy.common.load_public(ROOT,CID,'dev')

def verifier_inputs():
    entry=next(e for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==CID and e['split']=='dev')
    directory=ROOT/entry['path'];public=read(directory/'public.json')
    paths=[directory/'public.json',directory/'oracle.json',(directory/public['topology']).resolve(),ROOT/'labs/sixrouter/images.lock.json',ROOT/'labs/triangle3/images.lock.json']
    paths+=list((directory/'base').glob('*.conf'))
    return {str(p.relative_to(ROOT)):sha(p) for p in paths}


def scope():
    public,_,topology,_=public_data()
    # Oracle hash is verification-side scope only; never included in model payload.
    return admission.ir_hash({'case':CID,'public':public,'verification_inputs':verifier_inputs(),'graders':{p:sha(ROOT/p) for p in GRADERS}})

def frame(ir,configs,result):
    public,_,topology,base=public_data()
    return admission.snapshot(result,ir,configs,topology,public,scope(),base)


def capture(ir_path,configs,result):return frame(read(ir_path),configs,result)


def build_request(parent,observation,branch,rejected=None):
    from a1_intent_routing.unified_bgp_inline import view
    binding=admission.bind(parent,'BGP02-existing-leak-calibration')
    request=legacy.initial(CID);request['model']=model.MODEL;request['options']=deepcopy(model.OPTIONS)
    request['format']=atomic.schema({d['id'] for d in parent['devices']})
    request['messages'][0]['content']='Return JSON matching the atomic action schema. Every value is your choice. set_originate replaces the entire list; duplicate or overlapping writes are rejected as one transaction. Renderer never repairs your decisions. Preserve all original public intent requirements and verified preconditions. Partial patches may touch multiple dependent objects. Reply only with actions.'
    current=legacy.profile.feedback_groups(read(observation['result']),parent)
    body=admission.feedback(observation,targets(observation),branch,rejected,control_findings=current)
    request['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'current_ir':view(parent)},ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':json.dumps(body,ensure_ascii=False,separators=(',',':'))}]
    context=CorrectedGuard().measure(request)
    if not context['within_budget']:raise ValueError('No silent context trimming; frozen feedback exceeds budget')
    return request,binding,context


def targets(observation):
    return sorted(k for k,o in observation['observations'].items() if o['tool']=='bgp_export_tester' and o['property'].startswith('advertised:') and o['status']=='fail' and o['quality']=='verified')


def check():
    p=read(OUT/'manifest.json')
    if sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for name,h in p['files'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('Frozen source/evidence changed: '+name)
    return p


def lineage():
    from a1_intent_routing import unified_bgp_inline_v6 as profile,bgp_inline_compiler_v3 as old_codec
    _,_,_,base=public_data();rows=[]
    run=ROOT/'runs/unified-dev-inline-v6-20261205-01';state=read(run/'state.json')
    for key,t in state['trajectories'].items():
        if not key.startswith(CID):continue
        last_valid=None
        for record in t['records']:
            d=Path(record['directory']);response=read(d/'raw-response.json');paths=[d/'payload.json',d/'raw-response.json',d/'result.json',d/'record.json']
            row={'kind':'v6 full-IR attempt','trajectory':key,'round':record['round'],'parent_ir':last_valid,'verdict':record['status'],'ir_path':None}
            if record['materialization_valid']:
                wire=unique_json(response['message']['content']);ir,configs=profile.materialize(wire,base,base)
                if ir!=read(d/'ir.json') or configs!={p.stem:p.read_text() for p in (d/'configs').glob('*.conf')}:raise RuntimeError('V6 provenance mismatch')
                row.update(ir_path=str(d/'ir.json'),ir_sha256=admission.ir_hash(ir));last_valid=str(d/'ir.json');paths+=[d/'ir.json',*list((d/'configs').glob('*.conf'))]
            row['sha256']={str(p):sha(p) for p in paths};rows.append(row)
    source=ROOT/'runs/unified-dev-inline-v6-20261205-01/trials/dev_ebgp_prefix_02--A2--0/round-1'
    for directory in ('observed-bgp-object-repair-20261206-01','observed-bgp-object-repair-7b-20261206-02'):
        d=ROOT/'runs'/directory;wire=unique_json(read(d/'raw-response.json')['message']['content']);ir=old_codec.apply(read(source/'ir.json'),wire)
        if ir!=read(d/'ir.json') or old_codec.render(ir,base)!={p.stem:p.read_text() for p in (d/'configs').glob('*.conf')}:raise RuntimeError('Object patch provenance mismatch')
        adapted=deepcopy(wire);adapted['version']=atomic.VERSION
        try:atomic.apply(read(source/'ir.json'),adapted);classification='atomic-valid; native after-evidence missing, BF coverage retained'
        except PlanError as exc:classification='write-conflict: '+str(exc)
        paths=[source/'ir.json',d/'raw-response.json',d/'ir.json',d/'summary.json',*list((d/'configs').glob('*.conf'))]
        rows.append({'kind':'object patch','parent_ir':str(source/'ir.json'),'candidate_ir':str(d/'ir.json'),'classification':classification,'ir_sha256':admission.ir_hash(ir),'verdict':read(d/'summary.json')['status'],'sha256':{str(p):sha(p) for p in paths}})
    return {'records':rows,'hash_rule':'sorted object keys, list/rule ordering preserved','scope':'No historical verdict changed'}


def replay_record(path):
    check();d=Path(path).parent;record=read(path);parent=read(d/'parent-ir.json');patch=read(d/'patch.json')
    try:candidate,early=admission.propose(parent,patch,read(d/'binding.json'),read(d/'seen-before.json'))
    except PlanError as exc:
        if record['reason']!='codec_rejected':raise
        print('Replayed codec rejection:',exc);return
    if early:decision=early
    else:decision=admission.decide(read(d/'parent-frame.json'),read(d/'frame.json'),targets(read(d/'parent-frame.json')))
    if decision['reason']!=record['reason']:raise RuntimeError('Recorded admission differs from replay')
    print(json.dumps(decision,ensure_ascii=False,indent=2))


def make_handoff(records):
    selected=next((r for r in records if r.get('regressions')),next((r for r in records if r.get('patch_path')),records[0]))
    d=OUT/'trials'/selected['branch']/str(selected['index']);before=read(d/'parent-frame.json')
    target=next((o for o in before['observations'].values() if o['tool']=='bgp_export_tester' and o['property'].startswith('advertised:') and o['status']=='fail'),None)
    positive=next((o for o in before['observations'].values() if o['tool']=='lab_ping_tester' and o.get('property_id')=='traffic:0:reachability' and o['status']=='pass'),None)
    save(OUT/'claude-handoff.json',{'scope':'one real rejected proposal from predeclared dev pilot;do not rerun campaign','payload':str(d/'payload.json'),'raw_patch':str(d/'raw-response.json'),'parent_ir':str(d/'parent-ir.json'),'candidate_ir':str(d/'candidate-ir.json') if (d/'candidate-ir.json').exists() else None,
        'opposing_evidence':{'sender_leak':target,'flow_to_preserve':positive},'decision':selected,'versions':{'acceptor':admission.VERSION,'codec':atomic.VERSION,'model':model.MODEL,'digest':model.MODEL_DIGEST,'graders':{name:sha(ROOT/name) for name in GRADERS}},
        'minimal_offline_replay':'runs/batfish-venv/bin/python ops/patch_contract_study.py replay-record --record '+str(d/'decision.json'),
        'question':'Which IR decision/patch scope causes this rejection? Suggest a representation or dependency grouping that can fix the observed sender leak while preserving the evidenced flow, without synthesizing expected configs or weakening assertions.'})


def offline_replay():
    proof=read(ROOT/'results/bgp02-4b-native-fullpass-20261125/proof.json')
    for name,h in proof['artifact_sha256'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('181-check historical evidence changed: '+name)
    old_plan=read(SUCCESS_NATIVE/'plan.json')
    compatibility=[]
    for name,h in {**verifier_inputs(),**{name:sha(ROOT/name) for name in GRADERS}}.items():
        if name not in old_plan['files']:
            # Historical manifest omitted the topology file, but the exact old
            # topology/base are embedded in the raw, hash-verified request.
            if not name.startswith('topologies/'):raise RuntimeError('Historical input pin missing: '+name)
            old_body=json.loads(read(SUCCESS/CID/'payload.json')['messages'][1]['content'])
            current_body=json.loads(legacy.initial(CID)['messages'][1]['content'])
            if old_body['case_id']!=CID or old_body['topology']!=current_body['topology'] or old_body['base_configs']!=current_body['base_configs']:raise RuntimeError('Historical embedded topology/base differ')
            compatibility.append({'input':name,'verification':'raw historical request topology/base exactly equal current public view','request_sha256':sha(SUCCESS/CID/'payload.json')})
        elif old_plan['files'][name]!=h:raise RuntimeError('Historical grader/input incompatibility: '+name)
    sm=read(SUCCESS/'manifest.json');sp=ROOT/sm['parents'][CID]
    before=read(sp/'ir.json');wire=unique_json(read(SUCCESS/CID/'raw-response.json')['message']['content']);after=single.apply(before,wire)
    if after!=read(SUCCESS/CID/'ir.json'):raise RuntimeError('Historical successful raw patch does not reproduce IR')
    initial=proof['initial']['result'];final=proof['localized_repair']['result']
    a=capture(sp/'ir.json',sp/'configs',initial);b=capture(SUCCESS/CID/'ir.json',SUCCESS/CID/'configs',final)
    fail_keys=[k for k,o in a['observations'].items() if o['status']=='fail' and o['quality']=='verified' and o.get('property_id')=='traffic:0:reachability']
    positive=admission.decide(a,b,fail_keys)
    if not positive['promote'] or not positive['full_pass']:raise RuntimeError('Historical full-pass patch not admitted: '+str(positive))
    inverse_wire={'version':single.VERSION,'policy':next(p for p in before['policies'] if p['id']==wire['policy']['id'])}
    if single.apply(after,inverse_wire)!=before:raise RuntimeError('Inverse fixture provenance mismatch')
    regression=admission.decide(b,a,fail_keys)
    if not regression['regressions']:raise RuntimeError('Observed flow regression not rejected')
    duplicate_dir=ROOT/'runs/observed-bgp-object-repair-20261206-01'
    duplicate=unique_json(read(duplicate_dir/'raw-response.json')['message']['content']);duplicate['version']=atomic.VERSION
    duplicate_parent=read(ROOT/'runs/unified-dev-inline-v6-20261205-01/trials/dev_ebgp_prefix_02--A2--0/round-1/ir.json')
    h=admission.ir_hash(duplicate_parent)
    try:admission.propose(duplicate_parent,duplicate,admission.bind(duplicate_parent,'old-model'))
    except PlanError as e:blocked={'reason':str(e),'path':e.path,'parent_unchanged':admission.ir_hash(duplicate_parent)==h}
    else:raise RuntimeError('Duplicate target accepted')
    parent=capture(PARENT/'ir.json',PARENT/'configs',PARENT/'evaluation/result.json')
    if parent['blocked'] or not targets(parent) or any(o['quality']!='verified' for o in parent['observations'].values()):raise RuntimeError('Pilot parent lacks complete leak evidence')
    source_checks=[o for o in parent['observations'].values() if o['tool']=='source_rib_observer']
    if len(source_checks)!=2 or any(o['status']!='pass' for o in source_checks):raise RuntimeError('Need H2 at public source in both FRR main and BGP RIB')
    for suffix in ('traffic:0:reachability','traffic:1:reachability'):
        if not any(o.get('property_id')==suffix and o['tool']=='lab_ping_tester' and o['status']=='pass' and o['quality']=='verified' for o in parent['observations'].values()):raise RuntimeError('Both parent traffic directions must be verified')
    # V6 and 7B post-repair lack comparable full native after evidence; do not invent regression.
    limitations=['4B duplicate replay adapts only wire version on checking side; historical verdict unchanged',
        '181-check positive uses exact historical single-policy codec and endpoints; atomic lowering has new symbol names and needs one native compatibility check',
        'inverse historical successful patch proves loss of verified flows, but is not a leak-fixing model proposal',
        '7B object edit is valid but after-report lacks native flows and has coverage E; cannot prove or disprove native regression',
        'v6 round0 has no native export report; its later leak is newly observed, not a proven before/after export regression']
    save(OUT/'historical-parent-frame.json',a);save(OUT/'historical-success-frame.json',b)
    save(OUT/'parent-frame.json',parent)
    save(OUT/'lineage.json',lineage())
    result={'historical_input_compatibility':compatibility,'historical_positive_admission':positive,'historical_inverse_regression':regression,'duplicate_write_rejection':blocked,'limitations':limitations,'new_model_calls':0}
    save(OUT/'offline-replay.json',result)
    # Checking-only atomic conversion of known successful policy, never used in requests.
    policy=wire['policy'];decisions={'default':policy['default'],'rules':[{k:r[k] for k in ('prefix','action')} for r in policy['rules']]}
    actions=[{'op':'set_peer_policy','device_id':d['id'],'peer_id':p['id'],'direction':direction,'policy':decisions}
        for d in before['devices'] for p in d['peers'] for direction in ('import','export') if p[direction]==policy['id']]
    positive_patch={'version':atomic.VERSION,'actions':actions}
    positive_ir=atomic.apply(before,positive_patch)
    save(OUT/'controls/positive/patch.json',positive_patch);save(OUT/'controls/positive/ir.json',positive_ir)
    save(OUT/'controls/positive/parent-frame.json',a)
    # Real broad-deny regression fixture: same leak parent, sessions remain configured.
    parent_ir=read(PARENT/'ir.json')
    deny_patch={'version':atomic.VERSION,'actions':[{'op':'set_peer_policy','device_id':d['id'],'peer_id':p['id'],'direction':'export','policy':{'rules':[],'default':'deny'}} for d in parent_ir['devices'] for p in d['peers']]}
    save(OUT/'controls/deny-all/patch.json',deny_patch);save(OUT/'controls/deny-all/ir.json',atomic.apply(parent_ir,deny_patch));save(OUT/'controls/deny-all/parent-frame.json',parent)
    for label in ('positive','deny-all'):
        from a1_intent_routing.bgp_inline_compiler_v3 import render
        directory=OUT/'controls'/label;(directory/'configs').mkdir()
        for n,text in render(read(directory/'ir.json'),public_data()[3]).items():(directory/'configs'/(n+'.conf')).write_text(text)
    return parent


def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing study')
    OUT.mkdir();parent=offline_replay();parent_ir=read(PARENT/'ir.json')
    contexts={}
    for branch in ('control','treatment'):
        payload,binding,context=build_request(parent_ir,parent,branch)
        save(OUT/'initial'/branch/'payload.json',payload);save(OUT/'initial'/branch/'binding.json',binding);contexts[branch]=context
    # Same network inputs/options/schema; only feedback user message differs.
    a=read(OUT/'initial/control/payload.json');b=read(OUT/'initial/treatment/payload.json')
    assert {k:v for k,v in a.items() if k!='messages'}=={k:v for k,v in b.items() if k!='messages'} and a['messages'][:-1]==b['messages'][:-1]
    files=legacy.common.source_hashes();paths=[Path(__file__),ROOT/'ops/run_patch_contract_study.sh',ROOT/'tests/test_bgp_patch_acceptance.py',ROOT/'tests/test_patch_contract_study.py']
    # Parent and successful patch stay in verification-side manifest; model builder never reads them.
    paths+=list(OUT.rglob('*'));paths += [p for p in PARENT.rglob('*') if p.is_file()]
    proof=read(ROOT/'results/bgp02-4b-native-fullpass-20261125/proof.json');paths += [ROOT/p for p in proof['artifact_sha256']]
    paths += [ROOT/'results/bgp02-4b-native-fullpass-20261125/proof.json']
    files.update({str(p.relative_to(ROOT)):sha(p) for p in paths if p.is_file()})
    save(OUT/'manifest.json',{'version':admission.VERSION,'codec':atomic.VERSION,'scope':'one historical calibration leak parent;paired control/treatment diagnostic;not B0/B1/A1/A2 benchmark',
        'case_id':CID,'parents':[str(PARENT)],'parent_sha256':admission.ir_hash(parent_ir),'parent_origin':'public calibration control, not a fresh model synthesis',
        'branches':['control','treatment'],'proposals_per_branch':2,'max_calls':4,'hard_global_ceiling':8,'model':model.MODEL,'model_digest':model.MODEL_DIGEST,'options':model.OPTIONS,
        'contexts':contexts,'scope_id':scope(),'files':files,'pilot_target':'all initially failed native H2 sender advertisements','promotion':'verified target progress + all verified parent mandatory passes retained + no missing/coverage/disagreement',
        'source_requirement':'H2 source FRR main connected RIB and BGP RIB preserved separately','stopping':'full pass;2 proposals;or mandatory evidence blocked','primary_updated':False,
        'proposal_pdf':{'path':'/home/xuandong/4_Ai_UngDung/Doan/docs/Group12_Proposal.pdf','sha256':sha('/home/xuandong/4_Ai_UngDung/Doan/docs/Group12_Proposal.pdf')}})
    (OUT/'manifest.sha256').write_text(sha(OUT/'manifest.json')+'\n')
    save(OUT/'state.json',{'calibration':{},'branches':{},'calls_started':0,'restore':{'status':'not_run'}})
    print('Offline replay passed;1 parent,2branches,max4calls;zero new generation.',flush=True)


def summarize(state):
    records=[r for b in state['branches'].values() for r in b['records']]
    value={'version':admission.VERSION,'scope':'saved-parent diagnostic only','calls_started':state['calls_started'],'planned_max_calls':4,
        'codec_blocked':sum(r['reason']=='codec_rejected' for r in records),'write_conflict_blocked':sum(r['reason']=='codec_rejected' and ('Duplicate' in r.get('error','') or 'overlapping' in r.get('error','')) for r in records),'target_progress_proposals':sum(bool(r.get('target_progress')) for r in records),
        'regression_proposals':sum(bool(r.get('regressions')) for r in records),'full_pass':sum(bool(r.get('full_pass')) for r in records),
        'insufficient_evidence_proposals':sum(bool(r.get('insufficient')) or r['reason'] in ('generation_interrupted','context_blocked') for r in records),
        'accepted':sum(r.get('promote',False) for r in records),'records':records,'calibration':state['calibration'],'restore':state['restore'],'inflight':state.get('inflight'),'primary_updated':False}
    value['branches']={name:{'terminal':b['terminal'],'proposals':len(b['records']),'accepted':sum(r.get('promote',False) for r in b['records']),'full_pass':sum(r.get('full_pass',False) for r in b['records']),'blocked_before_call':b.get('blocked_before_call')} for name,b in state['branches'].items()}
    save(OUT/'summary.json',value)
    if records and all(b['terminal'] for b in state['branches'].values()) and len(state['branches'])==2 and not value['full_pass']:make_handoff(records)
    return value


def rejected_summary(patch,decision):
    actions=patch.get('actions',[]) if isinstance(patch,dict) else []
    compact=[{k:a[k] for k in ('op','device_id','peer_id','direction','prefixes') if k in a} for a in actions[:4]]
    return {'patch_sha256':admission.ir_hash(patch),'action_count':len(actions),'changed_objects_sample':compact,'observed_regressions':decision.get('regression_details',[])[:2],'reason':decision['reason'],'regressions':decision.get('regressions',[])[:8],
        'target_progress':decision.get('target_progress',[])[:8],'insufficient':decision.get('insufficient',[])[:4]}


def run():
    p=check()
    if os.geteuid()!=0:raise RuntimeError('Terminal sudo required for native before/after evidence')
    with acquire(ROOT):
        state=read(OUT/'state.json')
        if state.get('inflight'):raise RuntimeError('Interrupted attempt retained; audit before resume, never retry invisibly')
        if state['restore']['status']=='environment_error':raise RuntimeError('Review failed restore')
        session=OUT/('session-'+str(time.time_ns()));session.mkdir();state['restore']={'status':'pending','session':str(session)};save(OUT/'state.json',state)
        for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *unused:(OUT/'STOP').touch())
        try:
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
            # Only missing compatibility/regression controls, not old campaigns.
            for label in ('positive','deny-all'):
                if label in state['calibration']:
                    if not state['calibration'][label].get('assertion_pass'):raise RuntimeError('Recorded admission calibration failed; no retry or generation')
                    continue
                if (OUT/'STOP').exists():return
                d=OUT/'controls'/label;state['inflight']={'phase':'calibration','label':label};save(OUT/'state.json',state)
                result=evaluate(ROOT,CID,d/'configs',session/label)
                after=frame(read(d/'ir.json'),d/'configs',session/label/'result.json');before=read(d/'parent-frame.json')
                keys=[k for k,o in before['observations'].items() if o['status']=='fail' and o['quality']=='verified' and (o.get('property_id')=='traffic:0:reachability' if label=='positive' else o['tool']=='bgp_export_tester' and o['property'].startswith('advertised:'))]
                decision=admission.decide(before,after,keys);save(session/label/'admission.json',decision)
                ok=(decision['promote'] and decision['full_pass']) if label=='positive' else bool(decision['regressions']) and bool(decision['target_progress']) and not decision['promote']
                state['calibration'][label]={'assertion_pass':ok,'decision':decision,'result':str(session/label/'result.json')};state.pop('inflight');save(OUT/'state.json',state)
                if not ok:raise RuntimeError('Narrow admission calibration failed;no model generation')
            if len(state['calibration'])!=2 or not all(row.get('assertion_pass') for row in state['calibration'].values()):raise RuntimeError('All narrow calibration controls required before generation')
            client=StreamingClient(stop_file=OUT/'STOP');version,_=client.request('/api/version');tags,_=client.request('/api/tags')
            if version['version']!='0.40.16' or not any(m['name']==model.MODEL and m['digest'].removeprefix('sha256:')==model.MODEL_DIGEST for m in tags['models']):raise RuntimeError('Pinned model/service mismatch')
            initial_frame=read(OUT/'parent-frame.json')
            for branch in p['branches']:
                b=state['branches'].setdefault(branch,{'parent_ir':str(PARENT/'ir.json'),'parent_frame':str(OUT/'parent-frame.json'),'records':[],'seen':[p['parent_sha256']],'patch_seen':[],'parent_sha256':p['parent_sha256'],'parent_frame_sha256':admission.ir_hash(initial_frame),'terminal':None})
                while not b['terminal'] and len(b['records'])<2:
                    check()
                    if (OUT/'STOP').exists():return
                    if state['calls_started']>=min(p['max_calls'],8):raise RuntimeError('Generation budget exhausted')
                    ir=read(b['parent_ir']);before=read(b['parent_frame']);index=len(b['records'])
                    if admission.ir_hash(ir)!=b['parent_sha256'] or admission.ir_hash(before)!=b['parent_frame_sha256'] or before['ir_sha256']!=b['parent_sha256'] or not admission.verify_snapshot(before):raise RuntimeError('Current parent IR/evidence binding changed')
                    previous=b['records'][-1] if b['records'] else None
                    try:
                        payload,binding,ctx=build_request(ir,before,branch,previous.get('feedback_summary') if previous and not previous.get('promote') else None)
                    except ValueError as exc:
                        b['terminal']='context_blocked_before_call';b['blocked_before_call']=str(exc);save(OUT/'state.json',state);break
                    d=OUT/'trials'/branch/str(index);d.mkdir(parents=True);save(d/'payload.json',payload);save(d/'binding.json',binding);save(d/'parent-ir.json',ir);save(d/'parent-frame.json',before);save(d/'seen-before.json',b['seen']);save(d/'context.json',ctx)
                    state['calls_started']+=1;state['inflight']={'phase':'proposal','branch':branch,'index':index,'directory':str(d)};save(OUT/'state.json',state)
                    started=time.monotonic();patch=None;candidate=None;stage='generation';metrics,missing=metric_snapshot({});http=None;tool_seconds=None;tool_started=None;patch_digest=None;repeated_patch=False
                    stages={name:'not_run' for name in ('generation','binding','atomic','render','grader','admission')}
                    try:
                        response,http=client.chat_once(payload,1800,d/'raw-response.json');metrics,missing=metric_snapshot(response)
                        loaded,_=client.request('/api/ps');save(d/'loaded-model.json',loaded)
                        if response.get('prompt_eval_count')!=ctx['prompt_tokens'] or not any(m.get('digest','').removeprefix('sha256:')==model.MODEL_DIGEST and m.get('context_length')==model.OPTIONS['num_ctx'] for m in loaded.get('models',[])):raise RuntimeError('Exact tokenizer/model/context mismatch')
                        if response.get('done_reason')!='stop':
                            stages['generation']='incomplete';raise PlanError('Incomplete model patch')
                        stages['generation']='pass'
                        stage='codec'
                        try:patch=unique_json(response['message']['content'])
                        except (ValueError,TypeError) as exc:raise PlanError('Invalid JSON patch: '+str(exc)) from exc
                        save(d/'patch.json',patch)
                        patch_digest=admission.ir_hash(patch);repeated_patch=patch_digest in b.setdefault('patch_seen',[]);b['patch_seen'].append(patch_digest)
                        stages['binding']='pass' if binding==admission.bind(ir,binding['parent_id']) else 'fail'
                        candidate,early=admission.propose(ir,patch,binding,b['seen']);stages['atomic']='pass'
                        save(d/'candidate-ir.json',candidate)
                        if early:decision=dict(early,promote=False,full_pass=False);stages['admission']=early['reason']
                        else:
                            b['seen'].append(admission.ir_hash(candidate));(d/'configs').mkdir()
                            for n,text in atomic.render(candidate,public_data()[3]).items():(d/'configs'/(n+'.conf')).write_text(text)
                            stages['render']='pass';stage='evaluation';tool_started=time.monotonic()
                            result=evaluate(ROOT,CID,d/'configs',d/'evaluation');after=frame(candidate,d/'configs',d/'evaluation/result.json');save(d/'frame.json',after)
                            tool_seconds=time.monotonic()-tool_started;stages['grader']=result['status']
                            # The target set is scoped to the current parent; newly passed target checks become preconditions.
                            decision=admission.decide(before,after,targets(before));stages['admission']=decision['decision']
                            decision['regression_details']=[{k:after['observations'][key].get(k) for k in ('tool','device','property','property_id','expected','observed')} for key in decision['regressions'] if key in after['observations']]
                            if decision['promote']:
                                b['parent_ir']=str(d/'candidate-ir.json');b['parent_frame']=str(d/'frame.json');b['parent_sha256']=admission.ir_hash(candidate);b['parent_frame_sha256']=admission.ir_hash(after)
                            if result['status']=='environment_error' or decision.get('insufficient'):b['terminal']='mandatory_evidence_blocked'
                    except PlanError as exc:
                        if stage=='codec' and stages['atomic']=='not_run':stages['atomic']='fail'
                        decision={'decision':'reject','promote':False,'reason':'codec_rejected','error':str(exc),'path':exc.path,'full_pass':False}
                    except Exception as exc:
                        decision={'decision':'reject','promote':False,'reason':'generation_interrupted' if stage=='generation' else 'evidence_operation_failed','error':str(exc),'full_pass':False,'insufficient':['operation_failed']}
                        if tool_started is not None and tool_seconds is None:tool_seconds=time.monotonic()-tool_started
                        b['terminal']='mandatory_evidence_blocked'
                    decision.update(patch_sha256=patch_digest,repeated_patch=repeated_patch,stages=stages,branch=branch,index=index,parent_id=binding['parent_id'],parent_before_sha256=binding['parent_sha256'],
                        parent_after_sha256=admission.ir_hash(read(b['parent_ir'])),metrics=metrics,metrics_unavailable=missing,http_seconds=http,
                        elapsed_seconds=time.monotonic()-started,tool_seconds=tool_seconds,patch_path=str(d/'patch.json') if patch else None)
                    decision['feedback_summary']=rejected_summary(patch,decision)
                    save(d/'decision.json',decision);b['records'].append(decision);state.pop('inflight');save(OUT/'state.json',state)
                    print(branch,index,decision['reason'],'promote',decision['promote'],flush=True)
                    if decision['full_pass']:b['terminal']='full_pass'
                    elif len(b['records'])==2:b['terminal']='proposal_budget_exhausted'
                    save(OUT/'state.json',state);summarize(state)
        finally:
            legacy.OUT=OUT;legacy.restore(session,state);summarize(state)


def main():
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('action',choices=['prepare','check','run','resume','status','stop','replay-record']);parser.add_argument('--record',type=Path);a=parser.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='check':check();print('Pre/post study hashes verified;zero generation')
    elif a.action=='replay-record':
        if not a.record:parser.error('--record required')
        replay_record(a.record)
    elif a.action=='status':print(json.dumps(summarize(read(OUT/'state.json')),ensure_ascii=False,indent=2))
    elif a.action=='stop':(OUT/'STOP').touch()
    else:
        if a.action=='resume':check();(OUT/'STOP').unlink(missing_ok=True)
        run()
if __name__=='__main__':main()
