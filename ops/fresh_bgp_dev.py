"""Fresh dev BGP02 then BGP01. 1 initial + <=5 repairs/case; <=12 calls.

No calibration parent in generation. Reuses completed pre/post study only
on the verification side. Public full IR is used until semantic validation;
then only atomic patches may change that run's own parent.
"""
import argparse,json,os,signal,subprocess,sys,time
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops'),str(ROOT/'scripts')]
import patch_contract_study as verified
from a1_intent_routing import fresh_bgp_flow as flow,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from a1_intent_routing.bgp_plan import PlanError,unique_json
from a1_intent_routing.bgp_hybrid_eval import evaluate
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
from finish_bgp_7b_pair import CorrectedGuard
OUT=ROOT/'runs/fresh-bgp-prepost-dev-20261206-01'
CASES=['dev_ebgp_prefix_02','dev_ebgp_prefix_01']
read,save,sha=verified.read,verified.save,verified.sha


def public_data(cid):return verified.legacy.common.load_public(ROOT,cid,'dev')

def case_scope(cid):
    public,_,_,_=public_data(cid);entry=next(e for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==cid and e['split']=='dev');d=ROOT/entry['path']
    inputs=[d/'public.json',d/'oracle.json',(d/public['topology']).resolve(),*list((d/'base').glob('*.conf')),ROOT/'labs/sixrouter/images.lock.json']
    return admission.ir_hash({'case':cid,'files':{str(p):sha(p) for p in inputs},'grader':{p:sha(ROOT/p) for p in verified.GRADERS}})


def check():
    m=read(OUT/'manifest.json')
    if sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for name,h in m['files'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('Frozen input/source changed: '+name)
    return m


def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing fresh pilot')
    old=verified.check();summary=read(verified.OUT/'summary.json');state=read(verified.OUT/'state.json')
    if summary['full_pass']!=1 or summary['restore']['status']!='pass' or state.get('inflight') or not all(c['assertion_pass'] for c in state['calibration'].values()):raise RuntimeError('Completed pre/post study evidence not ready')
    record=read(verified.OUT/'trials/control/0/decision.json');f=read(verified.OUT/'trials/control/0/frame.json')
    if not record['full_pass'] or not admission.verify_snapshot(f):raise RuntimeError('Safe repair proof invalid')
    old_request=read(verified.OUT/'initial/control/payload.json')
    settings={k:deepcopy(old_request[k]) for k in ('model','options','keep_alive','think')}
    if settings['model']!=old['model'] or settings['options']!=old['options']:raise RuntimeError('Prior generation settings inconsistent')
    OUT.mkdir();save(OUT/'control-settings.json',settings);(OUT/'atomic-control-prompt.txt').write_text(old_request['messages'][0]['content']+'\n')
    contexts={};guard=CorrectedGuard()
    for cid in CASES:
        request=flow.initial_request(verified.legacy.initial(cid),settings,(ROOT/'prompts/bgp-fresh-global-v1.txt').read_text(),public_data(cid)[3])
        measured=guard.measure(request)
        if not measured['within_budget']:raise RuntimeError('Fresh initial context exceeds budget')
        save(OUT/'initial'/cid/'payload.json',request);save(OUT/'initial'/cid/'context.json',measured);contexts[cid]=measured
    files=verified.legacy.common.source_hashes()
    paths=[Path(__file__),ROOT/'ops/patch_contract_study.py',ROOT/'ops/run_fresh_bgp_dev.sh',ROOT/'tests/test_fresh_bgp_flow.py',ROOT/'tests/test_fresh_bgp_runner.py',ROOT/'prompts/bgp-fresh-global-v1.txt']
    paths+=list(OUT.rglob('*'));paths += [verified.OUT/'manifest.json',verified.OUT/'manifest.sha256',verified.OUT/'summary.json',verified.OUT/'state.json',verified.OUT/'trials/control/0/decision.json',verified.OUT/'trials/control/0/frame.json']
    paths += [Path(p) for p in f['files']]
    for c in state['calibration'].values():paths.append(Path(c['result']))
    files.update({str(p.relative_to(ROOT)):sha(p) for p in paths if p.is_file()})
    save(OUT/'manifest.json',{'version':flow.VERSION,'scope':'fresh two-case dev diagnostic;not primary/B0/B1/A1/A2 replacement','cases':CASES,'repeat':1,'max_calls':12,'max_repairs':5,
        'model':old['model'],'model_digest':old['model_digest'],'options':old['options'],'settings':settings,'initial_contract':'bgp-plan-v1 global IR, max8policies, no parent','repair_contract':atomic.VERSION,
        'initial_prompt':'prompts/bgp-fresh-global-v1.txt','feedback':'exact verified Control structured findings; latest rejected-attempt summary','context_counter':'count_context_qwen25_ollama.py',
        'case_scopes':{cid:case_scope(cid) for cid in CASES},'generator_inputs':'public intent/topology/base;then its own raw IR/parent/allowed feedback only',
        'transport':{'stream':True,'deadline_seconds':1800,'idle_timeout_seconds':60},'files':files,'primary_updated':False,'grader_changed':False,
        'stop':'full pass,6calls/case,context/API/infrastructure blocked,or no verified failure to target;candidate E is retained and stops case with parent unchanged'})
    (OUT/'manifest.sha256').write_text(sha(OUT/'manifest.json')+'\n')
    save(OUT/'state.json',{'calls_started':0,'cases':{},'restore':{'status':'not_run'}})
    print('Fresh public input prepared:BGP02 thenBGP01;max12calls;model/options match completed Control;zero generation')


def failure(status,gate,tool,error,path='$'):
    return {'status':status,'gate':gate,'reports':[],'errors':[{'tool':tool,'property':gate,'path':path,'observed':str(error)}],'network_checks_run':False}


def grade(cid,ir,d):
    _,_,topology,base=public_data(cid);scope=case_scope(cid)
    try:configs=atomic.render(ir,base)
    except PlanError as exc:
        result=failure('fail','render','ir_renderer',exc,exc.path);save(d/'result.json',result)
        save(d/'render-stage.json',{'rendered':False,'error':str(exc),'ir_sha256':admission.ir_hash(ir)})
        f={'version':admission.VERSION,'scope':scope,'ir_sha256':admission.ir_hash(ir),'grader_status':'fail','full_pass':False,'observations':{},'blocked':['network_checks_not_run'],
            'files':{str(d/'result.json'):sha(d/'result.json'),str(d/'candidate-ir.json'):sha(d/'candidate-ir.json')},'result':str(d/'result.json')}
        return result,flow.with_render_observation(f,scope,d/'render-stage.json',False)
    (d/'configs').mkdir()
    for node,text in configs.items():(d/'configs'/(node+'.conf')).write_text(text)
    save(d/'render-stage.json',{'rendered':True,'ir_sha256':admission.ir_hash(ir),'configs_sha256':{n:sha(d/'configs'/(n+'.conf')) for n in configs}})
    result=evaluate(ROOT,cid,d/'configs',d/'evaluation');save(d/'result.json',result)
    f=admission.snapshot(d/'evaluation/result.json',ir,d/'configs',topology,public_data(cid)[0],scope,base)
    f=flow.with_render_observation(f,scope,d/'render-stage.json',True)
    return result,f


def clean(log):
    log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('x') as stream:
        for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=240)


def retain_parent(c,ir,d,frame,round_index):
    c.update(parent_ir=str(d/'candidate-ir.json'),parent_frame=str(d/'frame.json'),parent_sha256=admission.ir_hash(ir),parent_frame_sha256=admission.ir_hash(frame))
    c.setdefault('bootstrap_round',round_index)


def assert_parent(c):
    ir=read(c['parent_ir']);f=read(c['parent_frame'])
    if admission.ir_hash(ir)!=c['parent_sha256'] or admission.ir_hash(f)!=c['parent_frame_sha256'] or f['ir_sha256']!=c['parent_sha256'] or not admission.verify_snapshot(f):raise RuntimeError('Parent/checkpoint evidence changed')
    return ir,f


def summarize(state):
    rows=[]
    for cid in CASES:
        c=state['cases'].get(cid,{});records=c.get('records',[])
        rows.append({'case_id':cid,'initial_verdict':records[0]['status'] if records else None,'repairs_observed':max(0,len(records)-1),'calls':len(records),
            'final_verdict':c.get('final_verdict'),'parent_verdict':c.get('parent_verdict'),'last_proposal_verdict':records[-1]['status'] if records else None,'terminal':c.get('terminal'),
            'rejected_patches':sum(r['mode']=='atomic_patch' and not r.get('promote') for r in records),'first_blocker':c.get('first_blocker'),
            'fresh_initial_ir':c.get('fresh_initial_ir'),'parent_ir':c.get('parent_ir'),'evidence':str(OUT/'cases'/cid),
            'atomic_full_pass_from_fresh':c.get('terminal')=='repaired_pass','atomic_fail_feedback_fullpass':bool(c.get('terminal')=='repaired_pass' and records and records[0]['status']=='fail')})
    value={'version':flow.VERSION,'scope':'fresh dev diagnostic only','calls_started':state['calls_started'],'ceiling':12,'cases':rows,'restore':state['restore'],'inflight':state.get('inflight'),'primary_updated':False,'grader_changed':False}
    save(OUT/'summary.json',value)
    if all(state['cases'].get(cid,{}).get('terminal') for cid in CASES):save_failure_analysis(state)
    return value


def save_failure_analysis(state):
    cid=next((cid for cid in CASES if state['cases'][cid].get('final_verdict')!='pass'),None)
    if cid is None:return
    c=state['cases'][cid]
    save(OUT/'failure-analysis.json',{'scope':'one predeclared trajectory, BGP02 priority, no model rerun','case_id':cid,'initial_verdict':c['records'][0]['status'] if c['records'] else None,
        'final_verdict':c.get('final_verdict'),'first_blocker':c.get('first_blocker'),'terminal':c['terminal'],
        'attempts':[{'round':r['round'],'mode':r['mode'],'status':r['status'],'reason':r['reason'],
          'payload':str(Path(r['directory'])/'payload.json'),'raw':str(Path(r['directory'])/'raw-response.json'),
          'result':str(Path(r['directory'])/'result.json'),'parent_before':r.get('parent_before_sha256'),'parent_after':r.get('parent_after_sha256'),
          'guard':{k:r.get(k) for k in ('regressions','target_progress','insufficient')}} for r in c['records']],
        'interpretation':'Interpret actual reports; do not turn missing/coverage into model failure or use a historical parent as fresh input.'})


def save_success_proof(cid,c):
    if c.get('final_verdict')!='pass':return
    files={}
    for r in c['records']:
        d=Path(r['directory'])
        for name in ('payload.json','raw-response.json','candidate-ir.json','parent-ir.json','binding.json','patch.json','result.json','frame.json','record.json'):
            p=d/name
            if p.exists():files[str(p)]=sha(p)
    save(OUT/'cases'/cid/'proof.json',{'case_id':cid,'origin':'fresh model output, no calibration parent','terminal':c['terminal'],
        'initial_verdict':c['records'][0]['status'],'repair_count':len(c['records'])-1,'atomic_patch_fullpass':c['terminal']=='repaired_pass',
        'network_grade':c.get('parent_verdict'),'files_sha256':files,'scope':'dev pilot, not generalization or primary update'})


def case_loop(cid,c,state,client,manifest):
    initial=read(OUT/'initial'/cid/'payload.json');guard=CorrectedGuard()
    while not c.get('terminal') and len(c['records'])<6:
        check()
        if (OUT/'STOP').exists():return
        if state['calls_started']>=12:raise RuntimeError('Hard12call ceiling')
        index=len(c['records']);parent=None;before=None;binding=None;mode='full_ir'
        try:
            if c.get('parent_ir'):
                parent,before=assert_parent(c);mode='atomic_patch'
                if not flow.target_keys(before):
                    c.update(terminal='no_verified_failure_target',final_verdict=before['grader_status']);break
                previous=c['records'][-1] if c['records'] else None
                rejected=previous.get('feedback_summary') if previous and not previous.get('promote') else None
                payload,binding,ctx=flow.patch_request(initial,parent,before,c['parent_id'],(OUT/'atomic-control-prompt.txt').read_text().strip(),guard,rejected)
            elif index:
                previous=Path(c['records'][-1]['directory']);last=read(previous/'raw-response.json')['message']['content']
                payload,ctx=flow.output_repair_request(initial,last,read(previous/'result.json'),guard)
            else:payload=deepcopy(initial);ctx=guard.measure(payload)
            if not ctx['within_budget']:raise ValueError('Initial context exceeds budget')
        except ValueError as exc:
            c.update(terminal='context_blocked_before_call',final_verdict='environment_error',context_error=str(exc));break
        d=OUT/'cases'/cid/('round-'+str(index));d.mkdir(parents=True)
        save(d/'payload.json',payload);save(d/'context.json',ctx);save(d/'seen-before.json',c['seen'])
        if parent is not None:save(d/'parent-ir.json',parent);save(d/'parent-frame.json',before);save(d/'binding.json',binding)
        state['calls_started']+=1;state['inflight']={'case_id':cid,'round':index,'mode':mode,'directory':str(d)};save(OUT/'state.json',state)
        started=time.monotonic();metrics,missing=metric_snapshot({});http=None;tool_seconds=None;tool_start=None;candidate=None;patch=None;phase='generation'
        row={'round':index,'mode':mode,'directory':str(d),'parent_before_sha256':admission.ir_hash(parent) if parent else None,'promote':False,'full_pass':False,'stages':{'output':'not_run','render':'not_run','network':'not_run','admission':'not_run'}}
        try:
            response,http=client.chat_once(payload,1800,d/'raw-response.json');metrics,missing=metric_snapshot(response)
            loaded,_=client.request('/api/ps');save(d/'loaded-model.json',loaded)
            if response.get('prompt_eval_count')!=ctx['prompt_tokens'] or not any(m.get('digest','').removeprefix('sha256:')==manifest['model_digest'] and m.get('context_length')==manifest['options']['num_ctx'] for m in loaded.get('models',[])):raise RuntimeError('Exact tokenizer/model/context mismatch')
            phase='output'
            if mode=='full_ir':
                candidate=flow.parse_initial(response,public_data(cid)[3]);row['stages']['output']='validated_full_ir'
            else:
                if response.get('done') is not True or response.get('done_reason')!='stop':raise PlanError('Incomplete atomic patch')
                try:patch=unique_json(response['message']['content'])
                except (ValueError,KeyError,TypeError) as exc:raise PlanError('JSON patch parse error: '+str(exc)) from exc
                save(d/'patch.json',patch);candidate,early=admission.propose(parent,patch,binding,c['seen']);row['stages']['output']='validated_atomic_patch'
                if early:row.update(early,promote=False,full_pass=False,status='fail');candidate_reason=early['reason']
            save(d/'candidate-ir.json',candidate);row['candidate_sha256']=admission.ir_hash(candidate)
            if mode=='full_ir' or not early:
                c['seen'].append(admission.ir_hash(candidate));phase='verification';tool_start=time.monotonic()
                result,after=grade(cid,candidate,d);tool_seconds=time.monotonic()-tool_start;save(d/'frame.json',after)
                row['stages']['render']='pass' if (d/'configs').exists() else 'fail';row['stages']['network']='not_run' if not result.get('reports') or len(result.get('reports',[]))<5 else result['status']
                row['status']=result['status'];row['grader_status']=result['status']
                if mode=='full_ir':
                    # Only this fresh call's validated model IR can bootstrap a parent.
                    retain_parent(c,candidate,d,after,index);c['fresh_initial_ir']=str(d/'candidate-ir.json')
                    row.update(reason='fresh_parent_bootstrap',promote=True,full_pass=after['full_pass'])
                else:
                    decision=admission.decide(before,after,flow.target_keys(before));row.update(decision,status=result['status']);row['stages']['admission']=decision['decision']
                    row['regression_details']=[{k:after['observations'][key].get(k) for k in ('tool','device','property','property_id','expected','observed')} for key in decision['regressions'] if key in after['observations']]
                    if decision['promote']:retain_parent(c,candidate,d,after,index)
                if row['full_pass']:c['terminal']='initial_pass' if index==0 else 'repaired_pass' if mode=='atomic_patch' else 'output_repaired_pass'
                elif flow.infrastructure_blocked(result) or (mode=='atomic_patch' and result['status']=='environment_error'):
                    c.update(terminal='mandatory_evidence_blocked',final_verdict='environment_error')
            else:
                result=failure('fail',row['reason'],'atomic_transaction','Candidate retained but not regraded');save(d/'result.json',result);row['stages']['admission']=row['reason']
        except PlanError as exc:
            result=failure('fail','output_contract' if mode=='full_ir' else 'atomic_transaction','output_validator',exc,exc.path);save(d/'result.json',result)
            row.update(status='fail',reason='invalid_full_ir' if mode=='full_ir' else 'codec_rejected',error=str(exc),path=exc.path);row['stages']['output']='incomplete' if 'Incomplete' in str(exc) else 'fail'
        except Exception as exc:
            if tool_start is not None and tool_seconds is None:tool_seconds=time.monotonic()-tool_start
            result=failure('environment_error',phase,'execution_environment',str(exc));save(d/'result.json',result)
            row.update(status='environment_error',reason='operation_blocked',error=str(exc));c.update(terminal='operation_blocked',final_verdict='environment_error')
        if not c.get('first_blocker') and row['status']!='pass':
            failed=[r for r in result.get('reports',[]) if r.get('status')!='pass']
            c['first_blocker']={'round':index,'mode':mode,'reason':row['reason'],'gate':result.get('gate'),
                'tool':failed[0]['tool'] if failed else (result.get('errors') or [{}])[0].get('tool'),
                'property':(failed[0].get('errors') or [{}])[0].get('property') if failed else (result.get('errors') or [{}])[0].get('property'),'result':str(d/'result.json')}
        row.update(metrics=metrics,metrics_unavailable=missing,http_seconds=http,tool_seconds=tool_seconds,elapsed_seconds=time.monotonic()-started,
            parent_after_sha256=c.get('parent_sha256'),patch_path=str(d/'patch.json') if patch is not None else None)
        row['feedback_summary']=verified.rejected_summary(patch,row)
        if row.get('error'):row['feedback_summary']['error']=row['error'];row['feedback_summary']['path']=row.get('path')
        save(d/'record.json',row);c['records'].append(row);state.pop('inflight')
        if c.get('parent_frame'):c['parent_verdict']=read(c['parent_frame'])['grader_status']
        if len(c['records'])>=6 and not c.get('terminal'):c['terminal']='repair_budget_exhausted'
        if c.get('terminal') not in ('operation_blocked','mandatory_evidence_blocked','context_blocked_before_call'):c['final_verdict']=c.get('parent_verdict',row['status'])
        if row['full_pass']:c['final_verdict']='pass';save_success_proof(cid,c)
        save(OUT/'state.json',state);summarize(state)
        print(cid,index,mode,row['status'],row['reason'],'parent',c.get('parent_sha256'),flush=True)


def run(resume=False):
    m=check()
    if os.geteuid()!=0:raise RuntimeError('Terminal sudo required for real lab')
    with acquire(ROOT):
        state=read(OUT/'state.json')
        if state.get('inflight'):raise RuntimeError('Interrupted attempt retained; audit before resume;no hidden retry')
        if state['restore']['status']=='environment_error':raise RuntimeError('Failed restore needs review')
        if resume:(OUT/'STOP').unlink(missing_ok=True)
        session=OUT/('session-'+str(time.time_ns()));session.mkdir();state['restore']={'status':'pending','session':str(session)};save(OUT/'state.json',state)
        for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *unused:(OUT/'STOP').touch())
        try:
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
            client=StreamingClient(stop_file=OUT/'STOP');version,_=client.request('/api/version');tags,_=client.request('/api/tags')
            if version['version']!='0.40.16' or not any(x['name']==m['model'] and x['digest'].removeprefix('sha256:')==m['model_digest'] for x in tags['models']):raise RuntimeError('Pinned service/model mismatch')
            for cid in m['cases']:
                c=state['cases'].setdefault(cid,{'records':[],'seen':[],'terminal':None,'parent_id':'fresh:'+cid,'parent_ir':None})
                if c['terminal']:continue
                if (OUT/'STOP').exists():break
                clean(session/(cid+'-clean.log'));c['clean_start_log']=str(session/(cid+'-clean.log'));save(OUT/'state.json',state)
                case_loop(cid,c,state,client,m)
                if c.get('terminal')=='operation_blocked':
                    state['global_blocker']={'case_id':cid,'reason':c['terminal']};break
        finally:
            try:clean(session/'restore.log');state['restore']={'status':'pass','session':str(session)}
            except Exception as exc:state['restore']={'status':'environment_error','error':str(exc),'session':str(session)}
            save(OUT/'state.json',state);summarize(state)
    if state['restore']['status']!='pass':raise RuntimeError('Restore failed;see state.json')


def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('action',choices=['prepare','check','run','resume','stop','status']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='check':check();print('Fresh pilot hashes verified;zero generation')
    elif a.action=='stop':(OUT/'STOP').touch()
    elif a.action=='status':print(json.dumps(summarize(read(OUT/'state.json')),ensure_ascii=False,indent=2))
    else:run(a.action=='resume')
if __name__=='__main__':main()
