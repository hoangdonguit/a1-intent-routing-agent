"""Two dev BGP initial generations with a pinned7B model and exact context preflight."""
import argparse
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import read,save,sha,generation
from a1_intent_routing.context import ContextBudgetError
from a1_intent_routing.ollama_client import OllamaClient,metric_snapshot
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/model-survey-7b-20261118'
TAG='qwen2.5:7b-instruct-q4_K_M'


class SurveyGuard:
    def measure(self,payload):
        proc=subprocess.run([str(ROOT/'runs/tokenizer-venv/bin/python'),str(ROOT/'scripts/count_context_qwen25.py')],input=json.dumps({'messages':payload['messages']},ensure_ascii=False),text=True,capture_output=True,timeout=30)
        if proc.returncode:raise ContextBudgetError(proc.stderr[-1000:])
        result=json.loads(proc.stdout);limit=payload['options']['num_ctx'];budget=payload['options']['num_predict']
        return dict(result,context_limit=limit,reserved_output=budget,margin=64,within_budget=result['prompt_tokens']+budget+64<=limit)


def model_metadata(client):
    version,_=client.request('/api/version')
    if version['version']!='0.40.16':raise RuntimeError('Ollama version changed')
    tags,_=client.request('/api/tags');tag=next(x for x in tags['models'] if x['name']==TAG)
    show,_=client.request('/api/show',{'model':TAG})
    if show['details']['quantization_level']!='Q4_K_M':raise RuntimeError('Quantization differs')
    return {'version':version,'tag':tag,'show':show}


def prepare(client):
    if (OUT/'plan.json').exists():raise RuntimeError('Preserve frozen survey')
    metadata=model_metadata(client);save(OUT/'model-metadata.json',metadata)
    config=read(OUT/'tokenizer-source.json');config['ollama_template_sha256']=hashlib.sha256(metadata['show']['template'].encode()).hexdigest();config['purpose']='Independent7B dev survey tokenizer; verify actual API count before accepting any candidate'
    target=ROOT/'configs/tokenizer-qwen25-7b.json'
    if target.exists() and read(target)!=config:raise RuntimeError('Preserve existing tokenizer pin')
    save(target,config);guard=SurveyGuard();branches=[];paths=[target,OUT/'model-metadata.json',OUT/'tokenizer-source.json']
    for cid in ['dev_ebgp_prefix_01','dev_ebgp_prefix_02']:
        source=ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-B1-0/round-0';payload=read(source/'request.json');record=read(source/'record.json')
        if sha(source/'request.json')!=record['request_sha256']:raise RuntimeError('Control request changed')
        old=deepcopy(payload);payload['model']=TAG
        restored=deepcopy(payload);restored['model']=old['model'];assert restored==old
        context=guard.measure(payload)
        if not context['within_budget']:raise RuntimeError('Survey context exceeds same original window')
        branches.append({'case_id':cid,'routers':['R1','R2','R3','R4','R5','R6'],'payload':payload,'context':context,'control_record':str(source/'record.json')})
        paths.extend([source/'request.json',source/'record.json'])
    paths += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
    save(OUT/'plan.json',{'scope':'2BGPdev cases,1repeat,change model only relative to actual4Bcontrols; same input/systemprompt/options; no general8dev or official success claim',
         'planned':2,'maximum_candidate_calls':2,'additional_preflight_calls':1,'generation_timeout_seconds':1800,'model_digest':metadata['tag']['digest'],'branches':branches,'source_sha256':{str(p):sha(p) for p in paths}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        client=OllamaClient(read(ROOT/'configs/experiment-v2.json')['endpoint'])
        if a.action=='prepare':prepare(client)
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen survey source changed: '+name)
        current=model_metadata(client)
        if current['tag']['digest']!=plan['model_digest']:raise RuntimeError('Model digest changed')
        print('Verified7B digest,2paired dev requests and local context; no official writes.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry; preserve survey')
        save(OUT/'started.json',{'maximum_candidate_calls':2,'preflight_calls':1})
        guard=SurveyGuard();probe={'model':TAG,'messages':[{'role':'system','content':'Answer briefly.'},{'role':'user','content':'Say OK.'}],'stream':False,'think':False,'options':dict(plan['branches'][0]['payload']['options'],num_predict=8),'keep_alive':'5m'}
        save(OUT/'preflight-request.json',probe);measured=guard.measure(probe);response,latency=client.chat_once(probe,1800,OUT/'preflight-response.json');metrics,missing=metric_snapshot(response)
        save(OUT/'preflight-metrics.json',{'metrics':metrics,'unavailable':missing,'http_seconds':latency,'context':measured})
        if response.get('prompt_eval_count')!=measured['prompt_tokens']:raise RuntimeError('7B API/local template token counts differ; no candidate generation')
        require_batfish(ROOT,OUT/'health');rows=[];error=None
        try:
            for b in plan['branches']:
                require_batfish(ROOT,OUT/('health-'+b['case_id']))
                _,record=generation(b,b['payload'],OUT/b['case_id'],client,guard,timeout=1800)
                record['repair_index']=0;save(OUT/b['case_id']/'record.json',record)
                row={'case_id':b['case_id'],'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),'tool_statuses':{r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},'metrics':record['metrics'],'http_seconds':record['http_seconds']};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Environment failed; stop')
        except Exception as exc:error=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'records':rows,'planned':2,'first_error':error,'lab_applied':False,'preflight_cost_separate':str(OUT/'preflight-metrics.json')})


if __name__=='__main__':main()
