"""Continue the declared candidate-facts diagnostic up to repair five, never retry official runs."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import read,save,sha,generation,pilot
from a1_intent_routing.candidate_facts import routing_facts
from a1_intent_routing.context import ContextGuard,bounded_feedback
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
SOURCE=ROOT/'runs/candidate-facts-probe-20261118'
OUT=ROOT/'runs/candidate-facts-continuation-20261118'


def next_payload(initial,latest,guard):
    request=read(latest/'request.json');response=read(latest/'raw-response.json');record=read(latest/'record.json')
    if sha(latest/'request.json')!=record['request_sha256']:raise RuntimeError('Saved request changed')
    configs=json.loads(response['message']['content'])['configs']
    if {name+'.conf':sha(latest/'candidate'/(name+'.conf')) for name in configs}!=record['candidate_sha256']:
        raise RuntimeError('Saved config changed')
    if any((latest/'candidate'/(name+'.conf')).read_text()!=text for name,text in configs.items()):raise RuntimeError('Raw/model config differs')
    errors=bounded_feedback(record['evaluation'])
    if record['evaluation']['status']!='fail' or not errors:raise RuntimeError('Continuation requires observed fail')
    original=initial['payload'];payload=deepcopy(original)
    body=json.loads(original['messages'][-1]['content']);body['candidate_facts']=routing_facts(configs,json.loads(original['messages'][1]['content'])['topology'])
    for count in range(len(errors),0,-1):
        body['errors']=errors[:count]
        payload['messages']=[*original['messages'][:2],{'role':'assistant','content':response['message']['content']},{'role':'user','content':json.dumps(body,ensure_ascii=False)}]
        if guard.measure(payload)['within_budget']:return payload,record
    raise RuntimeError('No complete error fits fixed context')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            summary=read(SOURCE/'summary.json')
            if summary.get('first_error') or len(summary['records'])!=2:raise RuntimeError('Need two completed source calls')
            if OUT.exists():raise RuntimeError('Preserve existing continuation')
            plan=read(SOURCE/'plan.json');hashes={}
            paths=[SOURCE/'summary.json',SOURCE/'plan.json',Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
            for branch in plan['branches']:
                d=SOURCE/branch['case_id'];paths += [d/'request.json',d/'raw-response.json',d/'record.json',*sorted((d/'candidate').glob('*.conf'))]
                record=read(d/'record.json')
                if record['evaluation']['status']=='fail':next_payload(branch,d,ContextGuard(ROOT))
            OUT.mkdir();save(OUT/'plan.json',{'scope':'Continue same diagnostic feedback/settings; maximum repair index5; stop if unchanged config or tools blocked; not standard A2 or official resume',
                'branches':plan['branches'],'maximum_additional_calls':7,'source_sha256':{str(x):sha(x) for x in paths}})
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen continuation source changed: '+name)
        print('Continuation checked; repair index never exceeds5; no official overwrite.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry; preserve attempt')
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint']);pre=OUT/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
        require_batfish(ROOT,OUT/'batfish-readiness');save(OUT/'started.json',{'max_additional_calls':7})
        rows=[];error=None
        try:
            for branch in plan['branches']:
                cid=branch['case_id'];latest=SOURCE/cid;prior=read(latest/'record.json')
                for index in range(branch['diagnostic_repair_index']+1,6):
                    if prior['evaluation']['status']!='fail':break
                    payload,_=next_payload(branch,latest,ContextGuard(ROOT));require_batfish(ROOT,OUT/f'health-{cid}-{index}')
                    directory=OUT/cid/f'round-{index}'
                    _,record=generation(branch,payload,directory,client,ContextGuard(ROOT),timeout=900)
                    record['repair_index']=index;save(directory/'record.json',record)
                    unchanged=record['candidate_sha256']==prior['candidate_sha256'];tools={r['tool']:r['status'] for r in record['evaluation'].get('reports',[])}
                    row={'case_id':cid,'repair_index':index,'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),'tool_statuses':tools,'unchanged_candidate':unchanged,'directory':str(directory)}
                    rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                    if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Environment failed; stop')
                    latest=directory;prior=record
                    if unchanged:break
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'records':rows,'first_error':error,'lab_applied':False})


if __name__=='__main__':main()
