"""Dev static public-representation diagnostic: two initial calls plus one saved-error repair."""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from dev_remediation_pilot import read,save,sha,generation,pilot
from a1_intent_routing.topology_view import router_endpoint_view
from a1_intent_routing.context import ContextGuard,repair_messages,EXPLICIT_REPAIR_INSTRUCTION
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/static-endpoints-probe-20261118'


def prepare():
    if OUT.exists():raise RuntimeError('No overwrite')
    branches=[];paths=[];guard=ContextGuard(ROOT)
    for cid in ('dev_static_01','dev_static_02'):
        d=ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-B1-0/round-0'
        record=read(d/'record.json');old=read(d/'request.json');assert sha(d/'request.json')==record['request_sha256']
        payload=deepcopy(old);body=json.loads(payload['messages'][1]['content']);body['topology']=router_endpoint_view(body['topology']);payload['messages'][1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
        assert payload['messages'][0]==old['messages'][0] and payload['options']==old['options'] and payload['model']==old['model']
        branches.append({'label':cid+'-initial','case_id':cid,'routers':['R1','R2','R3'],'payload':payload,'context':guard.measure(payload),'kind':'initial'})
        if cid=='dev_static_01':
            response=read(d/'raw-response.json');repair=deepcopy(payload)
            repair['messages'],selection=repair_messages(payload['messages'],response,'A2',record['evaluation'],payload,guard,feedback_instruction=EXPLICIT_REPAIR_INSTRUCTION)
            branches.append({'label':cid+'-repair','case_id':cid,'routers':['R1','R2','R3'],'payload':repair,'context':guard.measure(repair),'kind':'saved_error_repair','source':str(d),'feedback_selection':selection})
            paths.extend([d/'raw-response.json',*sorted((d/'candidate').glob('*.conf'))])
        paths.extend([d/'request.json',d/'record.json'])
    if not all(b['context']['within_budget'] for b in branches):raise RuntimeError('Context exceeds fixed budget')
    paths += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
    OUT.mkdir();save(OUT/'plan.json',{'scope':'3 prospective dev calls: two initial requests differ only in public topology representation from frozen controls; one saved-error repair also changes public representation, not standard A2 or official resume. No oracle/reference in requests.',
          'max_generation_calls':3,'branches':branches,'source_sha256':{str(p):sha(p) for p in paths}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':prepare()
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen diagnostic changed: '+name)
        print('3dev static endpoint-view requests checked; no grader/official changes.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('Preserve attempted run')
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint']);pre=OUT/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
        require_batfish(ROOT,OUT/'health');save(OUT/'started.json',{'maximum_calls':3});rows=[];error=None
        try:
            for b in plan['branches']:
                require_batfish(ROOT,OUT/('health-'+b['label']))
                _,record=generation(b,b['payload'],OUT/b['label'],client,ContextGuard(ROOT),timeout=900)
                record['repair_index']=int(b['kind']=='saved_error_repair');save(OUT/b['label']/'record.json',record)
                row={'case_id':b['case_id'],'label':b['label'],'kind':b['kind'],'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),'tool_statuses':{r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},'metrics':record['metrics']};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Environment failure retained')
        except Exception as exc:error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'planned':3,'records':rows,'first_error':error,'lab_applied':False})


if __name__=='__main__':main()
