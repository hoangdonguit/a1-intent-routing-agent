"""Dev-only continuation branch with explicit context compiler, max total repair index5."""
import argparse,json,sys,time
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'ops'))
from dev_remediation_pilot import read,save,sha,generation,check_candidate
from run_7b_bgp_survey import SurveyGuard,model_metadata
from a1_intent_routing.bgp_canonical import canonicalize,UnsupportedConfig,VERSION
from a1_intent_routing.context import bounded_feedback,EXPLICIT_REPAIR_INSTRUCTION
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-compiled-repairs-20261118'
SOURCE=ROOT/'runs/model-survey-7b-repairs-20261118'
CAL=ROOT/'runs/bgp-compiler-dev-20261118'


def build_request(initial,response,evaluation,guard):
    errors=bounded_feedback(evaluation)
    for error in errors:
        observed=error['observed']
        if str(error['property']).startswith('prefix:') and isinstance(observed,list):error['observed']={'present':bool(observed),'route_count':len(observed)}
    if not errors:raise RuntimeError('No observed failures; do not regenerate')
    payload=deepcopy(initial);public=json.loads(initial['messages'][1]['content'])
    for count in range(len(errors),0,-1):
        feedback={'status':'fail','compiler':{'version':VERSION,'scope':'Tool reordered literal commands into FRR contexts; raw model syntax status is preserved separately. It does not repair ASN, peer addresses or prefix policy.'},
            'instruction':EXPLICIT_REPAIR_INSTRUCTION+' Use public peer addresses exactly; never use a local address as a neighbor. Preserve complete base interfaces. Fix the actual prefix violations without inventing export bans. A prefix-list is inert unless the correct deny/permit route-map decision matches it and the map is attached.',
            'public_peers':public['topology']['inter_as_physical_peers'],'errors':errors[:count]}
        payload['messages']=[*initial['messages'],{'role':'assistant','content':response['message']['content']},{'role':'user','content':json.dumps(feedback,ensure_ascii=False)}]
        if guard.measure(payload)['within_budget']:return payload
    raise RuntimeError('No structured error fits fixed context')


def compile_candidate(directory,cid):
    raw=directory/'candidate';compiled=directory/'compiled';compiled.mkdir();transforms={}
    for path in sorted(raw.glob('*.conf')):
        text,report=canonicalize(path.read_text());(compiled/path.name).write_text(text);transforms[path.name]=report
    save(directory/'compiler.json',{'version':VERSION,'raw_config_sha256':{p.name:sha(p) for p in raw.glob('*.conf')},'compiled_config_sha256':{p.name:sha(p) for p in compiled.glob('*.conf')},'transforms':transforms,'not_raw_model_configs':True})
    evaluation=check_candidate(cid,compiled,directory/'compiled-verification');save(directory/'compiled-result.json',evaluation)
    return evaluation


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            if OUT.exists():raise RuntimeError('Preserve existing branch')
            calibration=read(CAL/'summary.json');parents=read(SOURCE/'summary.json');initial=read(ROOT/'runs/model-survey-7b-20261118/plan.json');branches=[];paths=[CAL/'plan.json',CAL/'summary.json',SOURCE/'summary.json',ROOT/'runs/model-survey-7b-20261118/plan.json']
            controls=[x for x in calibration['records'] if x['variant'] in ('reference','fault')]
            if len(controls)!=4 or not all(x.get('control_assertion') is True for x in controls):raise RuntimeError('Compiler controls not ready')
            for endpoint in parents['endpoints']:
                cid=endpoint['case_id'];source=Path(endpoint['directory']);index=endpoint['repair_index'];b=next(x for x in initial['branches'] if x['case_id']==cid)
                if not 0<=index<5:raise RuntimeError('No remaining allowed repairs')
                cal=CAL/cid/'7b-final';trans=read(cal/'transform.json');actual={p.name:sha(p) for p in (source/'candidate').glob('*.conf')}
                if actual!=trans['source_sha256']:raise RuntimeError('Compiled feedback source mismatch')
                evaluation=read(cal/'verification/result.json')
                if evaluation['status']!='fail':raise RuntimeError('Expected genuine compiled failure')
                response=read(source/'raw-response.json');build_request(b['payload'],response,evaluation,SurveyGuard())
                branches.append({**b,'source':str(source),'source_repair_index':index,'source_compiled_evaluation':str(cal/'verification/result.json')})
                paths.extend([source/'record.json',source/'raw-response.json',source/'request.json',cal/'transform.json',cal/'verification/result.json',*sorted((source/'candidate').glob('*.conf')),*sorted((cal/'compiled').glob('*.conf'))])
            paths += [Path(__file__).resolve(),ROOT/'ops/run_7b_bgp_survey.py',*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
            OUT.mkdir();save(OUT/'plan.json',{'scope':'2dev branches from7Brepair2, compiler enabled only here; index3..5 at most6calls. Raw statuses preserved; transformed pipeline results are separate, not standard A2 or official continuation.',
                'compiler':VERSION,'model_digest':initial['model_digest'],'maximum_new_calls':6,'branches':branches,'source_sha256':{str(p):sha(p) for p in paths}})
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen compiled branch changed: '+name)
        print('Verified compiler controls and exact failed-source feedback; max total index5; no official changes.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry')
        client=OllamaClient()
        if model_metadata(client)['tag']['digest']!=plan['model_digest']:raise RuntimeError('Model changed')
        require_batfish(ROOT,OUT/'health');save(OUT/'started.json',{'maximum_new_calls':6});rows=[];endpoints=[];failure=None
        try:
            for b in plan['branches']:
                cid=b['case_id'];previous=Path(b['source']);evaluation=read(b['source_compiled_evaluation']);response=read(previous/'raw-response.json');previous_hashes={p.name:sha(p) for p in (CAL/cid/'7b-final/compiled').glob('*.conf')}
                for index in range(b['source_repair_index']+1,6):
                    if evaluation['status']!='fail':break
                    payload=build_request(b['payload'],response,evaluation,SurveyGuard());require_batfish(ROOT,OUT/f'health-{cid}-{index}')
                    directory=OUT/cid/f'round-{index}';response,record=generation(b,payload,directory,client,SurveyGuard(),timeout=1800)
                    record['repair_index']=index;save(directory/'record.json',record);start=time.monotonic()
                    try:evaluation=compile_candidate(directory,cid)
                    except UnsupportedConfig as exc:evaluation={'status':'fail','gate':'compiler_unsupported','errors':[{'device':None,'property':'compiler_unsupported','expected':'documented single IPv4 BGP subset','observed':str(exc),'status':'fail','evidence':[str(directory/'raw-response.json')]}]};save(directory/'compiled-result.json',evaluation)
                    hashes={p.name:sha(p) for p in (directory/'compiled').glob('*.conf')};unchanged=hashes==previous_hashes
                    row={'case_id':cid,'repair_index':index,'raw_status':record['evaluation']['status'],'pipeline_status':evaluation['status'],'pipeline_gate':evaluation.get('gate'),'pipeline_tools':{r['tool']:r['status'] for r in evaluation.get('reports',[])},'compiled_unchanged':unchanged,'directory':str(directory),'metrics':record['metrics'],'compiler_and_extra_tool_seconds':time.monotonic()-start};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                    previous=directory;previous_hashes=hashes
                    if evaluation.get('gate')=='tool_environment' or record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Tool environment failed; preserve all results')
                    if unchanged:break
                endpoints.append({'case_id':cid,'directory':str(previous),'repair_index':index,'pipeline_status':evaluation['status']});save(OUT/'endpoints.json',endpoints)
        except Exception as exc:failure=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'records':rows,'endpoints':endpoints,'first_error':failure,'lab_applied':False})


if __name__=='__main__':main()
