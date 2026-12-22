"""Two prospective dev repair-action probes, not a benchmark or extra A2 round."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from dev_remediation_pilot import read,save,sha,check_candidate,pilot
from a1_intent_routing.config_edits import apply_edits,edit_schema,EDIT_VERSION
from a1_intent_routing.topology_view import router_endpoint_view
from a1_intent_routing.context import ContextGuard,bounded_feedback
from a1_intent_routing.ollama_client import OllamaClient,metric_snapshot
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/literal-edits-probe-20261118'
SOURCES=(('dev_static_01',0),('dev_ebgp_prefix_02',1))
INSTRUCTION='For this diagnostic repair turn only, return the edits JSON schema instead of full configs. Each edit replaces one unique literal substring in an existing router config. Choose minimal changes that fix the real verification errors, preserving already-working routing. Do not give explanations or a complete config. Use the public physical neighbor endpoint on the SAME link when choosing a directly reachable next hop; a remote router address on a different link is not adjacent. For prefix failures inspect the actual export maps and match statements before any unconditional permit. Do not invent restrictions beyond the original public intent.'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing probe')
    guard=ContextGuard(ROOT);branches=[];paths=[]
    for cid,index in SOURCES:
        source=ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-A2-0'/f'round-{index}'
        record=read(source/'record.json');request=read(source/'request.json');response=read(source/'raw-response.json')
        assert record['evaluation']['status']=='fail' and sha(source/'request.json')==record['request_sha256']
        configs=json.loads(response['message']['content'])['configs']
        assert all((source/'candidate'/(n+'.conf')).read_text()==text for n,text in configs.items())
        topology=json.loads(request['messages'][1]['content'])['topology']
        adjacency=topology.get('physical_links_by_router')
        if adjacency is None:adjacency=router_endpoint_view(topology)['physical_links_by_router']
        errors=[{k:x.get(k) for k in ('device','property','expected','observed','tool')} for x in bounded_feedback(record['evaluation'])]
        payload=deepcopy(request);payload['format']=edit_schema(configs)
        for error in errors:
            if str(error['property']).startswith('prefix:') and isinstance(error['observed'],list):
                routes=error['observed'];error['observed']={'present':bool(routes),'route_count':len(routes)}
        feedback={'status':'fail','errors':errors}
        if cid.startswith('dev_static_'):
            feedback['public_physical_neighbors']=adjacency
        else:
            feedback['public_directly_connected_host_lans']=topology['directly_connected_host_lans']
        payload['messages']=[*request['messages'][:2],{'role':'assistant','content':response['message']['content']},{'role':'system','content':INSTRUCTION},{'role':'user','content':json.dumps(feedback,ensure_ascii=False)}]
        # Trim observations only by stable violation prefix if budget requires it.
        while not guard.measure(payload)['within_budget']:
            if len(feedback['errors'])<=1:raise RuntimeError('Repair request exceeds context')
            feedback['errors'].pop();payload['messages'][-1]['content']=json.dumps(feedback,ensure_ascii=False)
        branches.append({'case_id':cid,'source':str(source),'source_round':index,'payload':payload,'context':guard.measure(payload),'source_configs':configs})
        paths.extend([source/'record.json',source/'request.json',source/'raw-response.json',*sorted((source/'candidate').glob('*.conf'))])
    paths += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
    OUT.mkdir();save(OUT/'plan.json',{'scope':'Two one-call literal-edit repair probes on the same saved dev sources as candidate-facts-v1; new action contract, not standard A2/full benchmark or sixth repair; no oracle/reference in payload',
        'version':EDIT_VERSION,'max_generation_calls':2,'branches':branches,'source_sha256':{str(p):sha(p) for p in paths}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':prepare()
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen source changed: '+name)
        print('Two literal-edit diagnostic requests verified; max2calls; no lab or official changes.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry; preserve attempted calls')
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint']);pre=OUT/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
        require_batfish(ROOT,OUT/'health');save(OUT/'started.json',{'maximum_calls':2});rows=[];error=None
        try:
            for b in plan['branches']:
                cid=b['case_id'];d=OUT/cid;d.mkdir();save(d/'request.json',b['payload']);save(d/'call-started.json',{'generation_called':True})
                require_batfish(ROOT,OUT/('health-'+cid));response,latency=client.chat_once(b['payload'],900,d/'raw-response.json');metrics,unavailable=metric_snapshot(response)
                if response.get('prompt_eval_count')!=b['context']['prompt_tokens']:raise RuntimeError('Tokenizer mismatch')
                start=time.monotonic();edit_error=None
                try:
                    edits=json.loads(response['message']['content']);configs=apply_edits(b['source_configs'],edits)
                except (ValueError,KeyError,TypeError) as exc:
                    edit_error=str(exc);configs=None;result={'status':'fail','gate':'edit_contract','errors':[{'property':'literal_edit','observed':edit_error}]}
                else:
                    save(d/'edits.json',edits);candidate=d/'candidate';candidate.mkdir()
                    for name,text in configs.items():(candidate/(name+'.conf')).write_text(text)
                    save(d/'transformation.json',{'version':EDIT_VERSION,'source':b['source'],'source_config_sha256':{n:sha(Path(b['source'])/'candidate'/(n+'.conf')) for n in b['source_configs']},'raw_patch_sha256':sha(d/'raw-response.json'),'mechanical_literal_edits_only':True})
                    result=check_candidate(cid,candidate,d/'verification')
                record={'case_id':cid,'repair_index':b['source_round']+1,'request_sha256':sha(d/'request.json'),'metrics':metrics,'unavailable':unavailable,'http_seconds':latency,'tool_seconds':time.monotonic()-start,'evaluation':result,
                    'candidate_sha256':{p.name:sha(p) for p in (d/'candidate').glob('*.conf')},'raw_response_format':'literal_edits_not_full_configs','official_benchmark':False,'lab_applied':False}
                save(d/'record.json',record);row={'case_id':cid,'status':result['status'],'gate':result.get('gate'),'tool_statuses':{r['tool']:r['status'] for r in result.get('reports',[])},'metrics':metrics,'edit_error':edit_error};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                if result.get('gate')=='tool_environment':raise RuntimeError('Environment failure retained')
        except Exception as exc:error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'planned':2,'records':rows,'first_error':error,'lab_applied':False})


if __name__=='__main__':main()
