"""Two fixed BGP dev initial calls with compact public facts and prefix-list export grammar."""
from copy import deepcopy
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from dev_remediation_pilot import read,save,sha,generation,pilot
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-compact-v10-20261118'
PROMPT=ROOT/'prompts/frr-bgp-v10-compact.txt'


def compact_public(body):
    topology=body['topology'];nodes={n['name']:n for n in topology['nodes']}
    routers={name:{'fixed_asn':body['fixed_asns'][name],'base_config':config,
                   'physical_connections':topology['physical_links_by_router'][name],
                   'peers':topology['inter_as_physical_peers'][name],
                   'local_host_lans':topology['directly_connected_host_lans'][name]}
             for name,config in body['base_configs'].items()}
    return {'case_id':body['case_id'],'task_group':body['task_group'],'intent':body['intent'],
            'routers':routers,'hosts':{n:v for n,v in nodes.items() if v['kind']=='host'}}


def prepare():
    if OUT.exists():raise RuntimeError('No overwrite')
    guard=ContextGuard(ROOT);branches=[];paths=[PROMPT]
    for cid in ['dev_ebgp_prefix_01','dev_ebgp_prefix_02']:
        source=ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-B1-0/round-0'
        original=read(source/'request.json');record=read(source/'record.json');assert sha(source/'request.json')==record['request_sha256']
        payload=deepcopy(original);payload['messages']=[{'role':'system','content':PROMPT.read_text()},{'role':'user','content':json.dumps(compact_public(json.loads(original['messages'][1]['content'])),ensure_ascii=False,separators=(',',':'))}]
        measured=guard.measure(payload)
        if not measured['within_budget']:raise RuntimeError('Context exceeds pinned limit')
        branches.append({'case_id':cid,'routers':['R1','R2','R3','R4','R5','R6'],'payload':payload,'context':measured})
        paths.extend([source/'request.json',source/'record.json'])
    paths += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
    OUT.mkdir();save(OUT/'plan.json',{'scope':'2dev initial calls, compact public representation and new generic prefix-list grammar; not single-factor attribution or official evaluation; no reference/oracle in payload',
        'planned':2,'maximum_generation_calls':2,'branches':branches,'prompt_path':str(PROMPT),'prompt_sha256':sha(PROMPT),'source_sha256':{str(p):sha(p) for p in paths}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':prepare()
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen source changed: '+name)
        print('Verified2 BGP dev requests, same existing model/options; no official evaluation.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry')
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint']);pre=OUT/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
        require_batfish(ROOT,OUT/'health');save(OUT/'started.json',{'maximum_calls':2});rows=[];error=None
        try:
            for b in plan['branches']:
                require_batfish(ROOT,OUT/('health-'+b['case_id']))
                _,record=generation(b,b['payload'],OUT/b['case_id'],client,ContextGuard(ROOT),timeout=900)
                record['repair_index']=0;save(OUT/b['case_id']/'record.json',record)
                row={'case_id':b['case_id'],'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),'tool_statuses':{r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},'metrics':record['metrics']};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Environment failed; preserve source')
        except Exception as exc:error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'planned':2,'records':rows,'first_error':error,'scope':plan['scope'],'lab_applied':False})


if __name__=='__main__':main()
