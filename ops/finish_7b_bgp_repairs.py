"""Two dev7B structured-feedback trajectories, max5repairs, stop on repeated candidate."""
import argparse,json,re,sys
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'ops'))
from dev_remediation_pilot import read,save,sha,generation
from run_7b_bgp_survey import SurveyGuard,model_metadata,TAG
from a1_intent_routing.context import EXPLICIT_REPAIR_INSTRUCTION
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
SOURCE=ROOT/'runs/model-survey-7b-20261118'
OUT=ROOT/'runs/model-survey-7b-repairs-20261118'


def repair_payload(initial,previous,guard):
    record=read(previous/'record.json');response=read(previous/'raw-response.json')
    if record['evaluation']['status']!='fail':raise RuntimeError('Only observed failure may generate repair')
    configs=json.loads(response['message']['content'])['configs'];body=json.loads(initial['messages'][1]['content']);errors=[]
    for error in record['evaluation'].get('errors',[]):
        if error.get('status')!='fail':continue
        row={k:error.get(k) for k in ['device','property','expected','observed','tool','evidence']}
        obs=row['observed']
        if isinstance(obs,dict) and 'returncode' in obs:
            row['observed']={k:obs.get(k) for k in ['returncode','stdout','stderr']}
            row['observed']['stdout']=str(obs.get('stdout',''))[:500];row['observed']['stderr']=str(obs.get('stderr',''))[:900]
        elif isinstance(obs,list) and str(row['property']).startswith('prefix:'):
            row['observed']={'present':bool(obs),'route_count':len(obs)}
        if isinstance(row['evidence'],list):row['evidence']=row['evidence'][:1]
        errors.append(row)
    if not errors:raise RuntimeError('Failure has no structured errors')
    interface_facts={n:{'candidate_interfaces':re.findall(r'^interface (\S+)',text,re.M),
                         'public_base_interfaces':re.findall(r'^interface (\S+)',body['base_configs'][n],re.M)} for n,text in configs.items()}
    feedback={'status':'fail','instruction':EXPLICIT_REPAIR_INSTRUCTION+' Preserve the COMPLETE base interface blocks. Route-map definitions are top-level and exit BGP context: put all map definitions before router bgp, then open router bgp before neighbor commands. Use only the original intent for export restrictions.',
              'candidate_public_interface_facts':interface_facts,'errors':errors}
    request=deepcopy(initial)
    for count in range(len(errors),0,-1):
        feedback['errors']=errors[:count];request['messages']=[*initial['messages'],{'role':'assistant','content':response['message']['content']},{'role':'user','content':json.dumps(feedback,ensure_ascii=False)}]
        if guard.measure(request)['within_budget']:return request
    raise RuntimeError('No complete failure fits same context')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            summary=read(SOURCE/'summary.json');prior=read(SOURCE/'plan.json')
            if summary.get('first_error') or len(summary['records'])!=2:raise RuntimeError('Initial survey incomplete')
            if OUT.exists():raise RuntimeError('No overwrite')
            files=[Path(__file__).resolve(),ROOT/'ops/run_7b_bgp_survey.py',SOURCE/'plan.json',SOURCE/'summary.json',*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))];branches=[]
            for b in prior['branches']:
                d=SOURCE/b['case_id'];record=read(d/'record.json')
                for name,digest in record['candidate_sha256'].items():
                    if sha(d/'candidate'/name)!=digest:raise RuntimeError('Source candidate drift')
                if record['evaluation']['status']=='fail':repair_payload(b['payload'],d,SurveyGuard())
                files.extend([d/'record.json',d/'raw-response.json',d/'request.json',*sorted((d/'candidate').glob('*.conf'))]);branches.append(b)
            OUT.mkdir();save(OUT/'plan.json',{'scope':'2dev7B structured-feedback pilot trajectories,1repeat; same initial/model/options as7B B1 controls, fixed feedback contract with actual errors/public interface facts; not8dev comparison or official evaluation',
                'maximum_repairs':5,'maximum_new_calls':10,'model_digest':prior['model_digest'],'branches':branches,'source_sha256':{str(p):sha(p) for p in files}})
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen source drift: '+name)
        print('Verified2dev repair trajectories; same initial/model/options, max5repairs; no official changes.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('Preserve attempted run; no retry')
        client=OllamaClient();metadata=model_metadata(client)
        if metadata['tag']['digest']!=plan['model_digest']:raise RuntimeError('Model digest drift')
        require_batfish(ROOT,OUT/'health');save(OUT/'started.json',{'max_new_calls':10});rows=[];endpoints=[];failure=None
        try:
            for b in plan['branches']:
                cid=b['case_id'];previous=SOURCE/cid;last=read(previous/'record.json')
                for index in range(1,6):
                    if last['evaluation']['status']!='fail':break
                    request=repair_payload(b['payload'],previous,SurveyGuard());require_batfish(ROOT,OUT/f'health-{cid}-{index}')
                    directory=OUT/cid/f'round-{index}';_,record=generation(b,request,directory,client,SurveyGuard(),timeout=1800)
                    record['repair_index']=index;save(directory/'record.json',record);unchanged=record['candidate_sha256']==last['candidate_sha256']
                    row={'case_id':cid,'repair_index':index,'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),'tool_statuses':{r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},'unchanged_candidate':unchanged,'directory':str(directory),'metrics':record['metrics']};rows.append(row);save(OUT/'progress.json',rows);print(row,flush=True)
                    previous=directory;last=record
                    if record['evaluation'].get('gate')=='tool_environment':raise RuntimeError('Tool environment failed; stop')
                    if unchanged:break
                endpoints.append({'case_id':cid,'directory':str(previous),'status':last['evaluation']['status'],'repair_index':last['repair_index']});save(OUT/'endpoints.json',endpoints)
        except Exception as exc:failure=f'{type(exc).__name__}: {exc}';raise
        finally:save(OUT/'summary.json',{'scope':plan['scope'],'records':rows,'endpoints':endpoints,'first_error':failure,'lab_applied':False})


if __name__=='__main__':main()
