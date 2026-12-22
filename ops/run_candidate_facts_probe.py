"""Two predeclared saved-dev repair diagnostics; never an extra official repair."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import read,save,sha,generation,pilot
from a1_intent_routing.candidate_facts import routing_facts,VERSION
from a1_intent_routing.context import ContextGuard,bounded_feedback,EXPLICIT_REPAIR_INSTRUCTION
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire

OUT=ROOT/'runs/candidate-facts-probe-20261118'
SOURCES=(('dev_static_01',0),('dev_ebgp_prefix_02',1))


def prepare():
    guard=ContextGuard(ROOT);branches=[];hashes={}
    for cid,index in SOURCES:
        source=ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-A2-0'/f'round-{index}'
        record=read(source/'record.json');request=read(source/'request.json');response=read(source/'raw-response.json')
        assert record['repair_index']==index and record['evaluation']['status']=='fail'
        assert sha(source/'request.json')==record['request_sha256']
        configs=json.loads(response['message']['content'])['configs']
        assert all((source/'candidate'/f'{name}.conf').read_text()==text for name,text in configs.items())
        public=json.loads(request['messages'][1]['content'])
        facts=routing_facts(configs,public['topology'])
        errors=bounded_feedback(record['evaluation']);payload=deepcopy(request)
        # Public input and system prompt stay exact; only diagnostic feedback differs.
        for count in range(len(errors),0,-1):
            body={'status':'fail','instruction':EXPLICIT_REPAIR_INSTRUCTION+' Use the candidate-local facts to inspect next-hop resolution and policy matching. Compare each offending prefix to the actual prefix-list and route-map attachments. Make changes that address the violations; do not invent restrictions absent from the original intent.',
                  'candidate_facts':facts,'errors':errors[:count]}
            payload['messages']=[*request['messages'][:2],{'role':'assistant','content':response['message']['content']},{'role':'user','content':json.dumps(body,ensure_ascii=False)}]
            measured=guard.measure(payload)
            if measured['within_budget']:break
        else:raise RuntimeError('Facts plus one real error exceed context; no generation')
        assert payload['model']==request['model'] and payload['options']==request['options']
        branches.append({'case_id':cid,'routers':sorted(configs),'source_round':index,'diagnostic_repair_index':index+1,
                         'payload':payload,'context':measured,'errors_sent':count,'errors_available':len(errors),'source':str(source)})
        for path in [source/'record.json',source/'request.json',source/'raw-response.json',*sorted((source/'candidate').glob('*.conf'))]:hashes[str(path)]=sha(path)
    for path in [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]:hashes[str(path)]=sha(path)
    return {'scope':'Two one-repair candidate-facts diagnostics on saved dev rounds, not resume, not standard A2, not official or full benchmark; preserve exhausted trajectories',
            'version':VERSION,'planned':2,'maximum_generation_calls':2,'branches':branches,'source_sha256':hashes}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['prepare','check','run']);a=parser.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            if OUT.exists():raise RuntimeError('Preserve existing probe; no overwrite')
            plan=prepare();OUT.mkdir();save(OUT/'plan.json',plan)
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen probe source changed: '+name)
        print('Checked two saved-dev diagnostic requests; no official retry or lab mutation.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry: preserve started probe')
        python=ROOT/'runs/batfish-venv/bin/python'
        subprocess.run([str(python),str(ROOT/'scripts/ollama_local.py'),'start'],check=True,cwd=ROOT)
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint'])
        pre=OUT/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
        require_batfish(ROOT,OUT/'batfish-readiness');save(OUT/'started.json',{'maximum_calls':2})
        rows=[];error=None
        try:
            for branch in plan['branches']:
                require_batfish(ROOT,OUT/('health-'+branch['case_id']))
                _,record=generation(branch,branch['payload'],OUT/branch['case_id'],client,ContextGuard(ROOT),timeout=900)
                record['repair_index']=branch['diagnostic_repair_index'];save(OUT/branch['case_id']/'record.json',record)
                tools={r['tool']:r['status'] for r in record['evaluation'].get('reports',[])}
                row={'case_id':branch['case_id'],'status':record['evaluation']['status'],'tool_statuses':tools,'metrics':record['metrics']};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Tool environment failed; no further generation')
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'planned':2,'records':rows,'first_error':error,'scope':plan['scope'],'lab_applied':False})


if __name__=='__main__':main()
