"""One frozen BGP02 A2 repair from saved model output; offline diagnostic only."""
from pathlib import Path
import json,sys,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),str(ROOT/'ops')]
import unified_dev_inline_v6 as runner
from a1_intent_routing import bgp_object_7b as profile
from finish_bgp_7b_pair import CorrectedGuard
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing import bgp_inline_compiler_v3 as codec
from a1_intent_routing.bgp_inline_policy import schema as edit_schema
from a1_intent_routing.bgp_plan import unique_json,digest
from a1_intent_routing.bgp_public_precheck_v3 import audit,PROFILE
from a1_intent_routing.verifiers import syntax_checker,Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/observed-bgp-object-repair-7b-20261206-02'
SOURCE=ROOT/'runs/unified-dev-inline-v6-20261205-01/trials/dev_ebgp_prefix_02--A2--0/round-1'
CID='dev_ebgp_prefix_02'
read,save,sha=runner.read,runner.save,runner.sha


def build_payload(initial,plan,result):
    from copy import deepcopy
    request=deepcopy(initial);request['options']['num_predict']=1536
    request['format']=edit_schema({d['id'] for d in plan['devices']})
    request['messages'][0]['content']='Return only JSON actions matching the schema. Select the router/peer objects and new values yourself. Apply each selected edit literally; all unselected model decisions remain unchanged. Use the actual observed failures below and preserve every original public requirement. Coverage warnings are not proof of invalid FRR. No configuration or policy is repaired by the client.'
    roots=[]
    for report in result.get('reports',[]):
        for error in report.get('errors',[]):
            prop=error.get('property','');row={k:error[k] for k in ('device','property','expected') if k in error}
            if prop=='bgp_origination_coverage':
                row['observed']=[{k:g[k] for k in ('device','statement','prefix','reason') if k in g} for g in error.get('observed',[])]
                row['meaning']='Observed pinned-model coverage limitation; not invalid FRR. Preserve public requirements when choosing changes.'
            elif prop=='convergence':
                row['observed']='Native convergence check failed; detailed observations remain in local evidence. Per-prefix and advertisement failures below are actual observations.'
            elif prop.startswith('prefix:'):row['observed']=error.get('observed')
            elif prop.startswith(('advertised:','export_policy:')):row['observed']=error.get('observed')
            elif 'reachability' in prop:row['observed']=error.get('observed')
            else:continue
            row['tool']=report['tool'];roots.append(row)
    request['messages']=[request['messages'][0],request['messages'][1],
        {'role':'assistant','content':json.dumps(profile.view(plan),ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':json.dumps({'status':'environment_error','observed_failures_and_coverage':roots,
            'scope':'Mixed native/export failures and coverage retained; no full-pass claim. Repair original requirements, not only one failed check.'},ensure_ascii=False,separators=(',',':'))}]
    return request


def check():
    p=read(OUT/'manifest.json')
    if sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest changed')
    for name,h in p['files'].items():
        if sha(ROOT/name)!=h:raise RuntimeError('Source/input changed: '+name)
    return p


def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing diagnostic')
    initial=runner.initial(CID);plan=read(SOURCE/'ir.json');result=read(SOURCE/'result.json')
    last=read(SOURCE/'raw-response.json')['message']['content']
    public,_,topology,base=runner.common.load_public(ROOT,CID,'dev')
    payload=read(ROOT/'runs/observed-bgp-object-repair-20261206-01/payload.json')
    payload['model']=profile.MODEL
    ctx=CorrectedGuard().measure(payload)
    if not ctx['within_budget']:raise RuntimeError('Diagnostic context overflow')
    OUT.mkdir();save(OUT/'payload.json',payload);save(OUT/'context.json',ctx)
    files=runner.common.source_hashes()
    paths=[Path(__file__),ROOT/'ops/unified_dev_inline_v5.py',ROOT/'tests/test_unified_inline_v5_runner.py',OUT/'payload.json',OUT/'context.json']
    paths+=list(SOURCE.glob('*.json'))+[ROOT/'runs/observed-bgp-object-repair-20261206-01/payload.json',ROOT/'ops/finish_bgp_7b_pair.py']
    files.update({str(p.relative_to(ROOT)):sha(p) for p in paths})
    save(OUT/'manifest.json',{'version':profile.VERSION,'kind':'one object-edit diagnostic from actual native/Batfish/export errors; not standard A2, not evaluation',
        'case_id':CID,'max_calls':1,'parent':str(SOURCE),'model':profile.MODEL,'options':payload['options'],'files':files,'primary_updated':False})
    (OUT/'manifest.sha256').write_text(sha(OUT/'manifest.json')+'\n')
    print('Prepared exactly one call; context',ctx['prompt_tokens'],flush=True)


def run():
    check()
    if (OUT/'started.json').exists():raise RuntimeError('Already started; audit existing result, never retry')
    with acquire(ROOT):
        subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(OUT/'health')],check=True,timeout=180)
        client=StreamingClient(stop_file=OUT/'STOP')
        version,_=client.request('/api/version');tags,_=client.request('/api/tags')
        assert version['version']=='0.40.16'
        assert any(m['name']==profile.MODEL and m['digest'].removeprefix('sha256:')==profile.MODEL_DIGEST for m in tags['models'])
        unload,_=client.request('/api/generate',{'model':'qwen3:4b-instruct-2507-q4_K_M','keep_alive':0},timeout=60)
        save(OUT/'unload-idle-4b.json',unload)
        payload=read(OUT/'payload.json')
        ctx=CorrectedGuard().measure(payload)
        if not ctx['within_budget']:raise RuntimeError('Context overflow')
        save(OUT/'started.json',{'at_ns':time.time_ns(),'max_calls':1,'payload_sha256':sha(OUT/'payload.json')})
        print('START one real model repair; no automatic retries',flush=True)
        response,seconds=client.chat_once(payload,1200,OUT/'raw-response.json');metrics,missing=metric_snapshot(response)
        ps,_=client.request('/api/ps');save(OUT/'loaded-model.json',ps)
        if response.get('prompt_eval_count')!=ctx['prompt_tokens'] or not any(m.get('digest','').removeprefix('sha256:')==profile.MODEL_DIGEST and m.get('context_length')==profile.OPTIONS['num_ctx'] for m in ps.get('models',[])):
            raise RuntimeError('Exact counter/model/context mismatch; keep raw')
        public,_,topology,base=runner.common.load_public(ROOT,CID,'dev');reports=[];plan=None;wire=None
        try:
            if response.get('done_reason')!='stop':raise ValueError('Incomplete output')
            wire=unique_json(response['message']['content']);plan=codec.apply(read(SOURCE/'ir.json'),wire);configs=codec.render(plan,base)
            save(OUT/'ir.json',plan);(OUT/'configs').mkdir()
            for n,text in configs.items():(OUT/'configs'/(n+'.conf')).write_text(text)
        except (ValueError,KeyError,TypeError) as exc:
            result={'status':'fail','gate':'output_contract','errors':profile.validation_errors(exc,wire)}
        else:
            files={n:OUT/'configs'/(n+'.conf') for n in base}
            reports.append(syntax_checker(files,topology,read(ROOT/'labs/sixrouter/images.lock.json'),Evidence(OUT/'syntax')).to_dict())
            if reports[-1]['status']=='pass':reports.append(check_protocols(topology,files,public['specification']['allowed_protocols'],fixed_asns=public['specification']['bgp']['asns']))
            if all(r['status']=='pass' for r in reports):reports.append(audit(plan,public,topology,profile=PROFILE))
            if all(r['status']=='pass' for r in reports):
                from a1_intent_routing.batfish import verify
                from a1_intent_routing.bgp_hybrid_eval import load_case
                from a1_intent_routing.contracts import CaseOracle
                _,_,_,directory=load_case(ROOT,CID);raw=read(directory/'oracle.json')
                oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
                reports.append(verify(topology,oracle,files,OUT/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[])))
            statuses=[r['status'] for r in reports]
            result={'status':'environment_error' if 'environment_error' in statuses else 'fail' if 'fail' in statuses else 'environment_error',
                'gate':'offline_diagnostic','errors':[dict(e,tool=r['tool']) for r in reports for e in r.get('errors',[])]}
        result.update(reports=reports,full_verified_pass=False,lab_run=False,calls=1,metrics=metrics,metrics_unavailable=missing,http_seconds=seconds,
            candidate_decisions_changed=plan!=read(SOURCE/'ir.json') if plan else None,parent=str(SOURCE),primary_updated=False)
        save(OUT/'summary.json',result);print(json.dumps(result,ensure_ascii=False),flush=True)

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'check'
    if action=='prepare':prepare()
    elif action=='run':run()
    elif action=='check':check();print('Frozen one-call diagnostic verified;0generation')
    else:raise SystemExit('prepare/check/run')
