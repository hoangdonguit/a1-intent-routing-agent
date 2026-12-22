"""One static smoke then one independent pilot trial per ready dev case. No repairs."""
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.ollama_client import OllamaClient,LocalAPIError,metric_snapshot
from a1_intent_routing.one_pass import load_public_case,build_request,parse_configs,ModelOutputError
spec=importlib.util.spec_from_file_location('pilot_evaluator',ROOT/'scripts/verify_dev.py')
evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
lab=evaluator.lab
SETTINGS=json.loads((ROOT/'configs/one-pass-pilot.json').read_text())
CASES=['dev_static_01','dev_ospf_01','dev_path_regression_01']


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def check_model(client,out):
    version,_=client.request('/api/version')
    tags,_=client.request('/api/tags')
    show,_=client.request('/api/show',{'model':SETTINGS['model']['tag']})
    save(out/'model-preflight.json',{'version':version,'tags':tags,'show':show})
    if version.get('version')!=SETTINGS['ollama']['version']: raise LocalAPIError('Ollama version mismatch')
    match=next((m for m in tags.get('models',[]) if m['name']==SETTINGS['model']['tag']),None)
    if not match or match['digest'].removeprefix('sha256:')!=SETTINGS['model']['digest']: raise LocalAPIError('Model digest mismatch')
    if show.get('details',{}).get('quantization_level')!=SETTINGS['model']['quantization']: raise LocalAPIError('Quantization mismatch')
    if 'apache' not in show.get('license','').lower(): raise LocalAPIError('Expected Apache model license')


def monitor_gpu(stop,samples):
    while not stop.is_set():
        try:
            r=subprocess.run(['nvidia-smi','--query-gpu=memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits'],
                              text=True,capture_output=True,timeout=5)
            samples.append({'at':datetime.now().astimezone().isoformat(),'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
        except (OSError,subprocess.TimeoutExpired) as exc:samples.append({'error':str(exc)})
        stop.wait(1)


def clean_base(label):
    session=lab.Session(label)
    lab.destroy(session);lab.deploy(session);session.finish('pass',label+' static base clean')
    return str(session.evidence)


def run_trial(case_id,label,out,client):
    out.mkdir(parents=True,exist_ok=False)
    start=time.monotonic(); tool_seconds=0.0
    record={'case_id':case_id,'phase':label,'method':'one_pass','pilot_only':True,'official_evaluation':False,
            'trial_index':0,'attempt_index':0,'repair_count':0,'generation_calls':0,
            'status':None,'coverage':[],'model':SETTINGS['model'],'generation_settings':SETTINGS['options'],
            'prompt_version':SETTINGS['prompt_version'],'think':SETTINGS['think'],'input_tokens':None,'output_tokens':None,
            'client_latency_seconds':None,'llm_seconds':None,'tool_seconds':None,'total_seconds':None,
            'generation_http_success':False,'configs_available':False,'syntax_status':None,'lab_status':None,'unavailable':{},'errors':[],'batfish':'not_implemented'}
    record.update(metric_snapshot({})[0])
    try:
        check_model(client,out)
        case,topology,base=load_public_case(ROOT,case_id)
        request=build_request(case,topology,base,SETTINGS)
        save(out/'request.json',request)
        record['request_sha256']=hashlib.sha256((out/'request.json').read_bytes()).hexdigest()
        ready=lab.source_hashes()
        reset_start=time.monotonic()
        try:record['initial_reset']=clean_base('one-pass-before-generation')
        finally:
            record['reset_seconds']=time.monotonic()-reset_start;tool_seconds+=record['reset_seconds']
        stop=threading.Event();samples=[];thread=threading.Thread(target=monitor_gpu,args=(stop,samples),daemon=True)
        thread.start();record['generation_calls']=1; call_start=time.monotonic()
        try:
            response,latency=client.chat_once(request,SETTINGS['generation_timeout_seconds'],out/'raw-response.json')
            record['client_latency_seconds']=latency;record['generation_http_success']=True
        finally:
            if record['client_latency_seconds'] is None:record['client_latency_seconds']=time.monotonic()-call_start
            stop.set();thread.join(timeout=6);save(out/'gpu-during-generation.json',samples)
        metrics,unavailable=metric_snapshot(response);record.update(metrics);record['unavailable'].update(unavailable)
        record['llm_seconds']=metrics['api_total_seconds']
        record['done']=response.get('done');record['done_reason']=response.get('done_reason')
        save(out/'assistant-message.json',response.get('message'))
        try:
            ps,_=client.request('/api/ps');save(out/'loaded-models.json',ps)
            env=os.environ.copy();env['OLLAMA_HOST']='127.0.0.1:11434'
            process=subprocess.run([str(ROOT/f'runs/tools/ollama-{SETTINGS["ollama"]["version"]}/bin/ollama'),'ps'],
                                   env=env,capture_output=True,text=True,timeout=10)
            save(out/'ollama-ps.json',{'returncode':process.returncode,'stdout':process.stdout,'stderr':process.stderr})
        except (LocalAPIError,OSError,subprocess.TimeoutExpired) as exc:record['unavailable']['offload_snapshot']=str(exc)
        configs=parse_configs(response,[n.name for n in topology.nodes if n.kind=='router'])
        candidate=out/'generated-configs';candidate.mkdir()
        for node,text in configs.items():(candidate/f'{node}.conf').write_text(text)
        record['configs_available']=True
        # Oracle/solution provenance is evaluator-only. No result is fed back to the model.
        tool_start=time.monotonic()
        try:evaluated=evaluator.run_case(case_id,candidate,out/'evaluation',variant='one_pass')
        finally:
            record['evaluation_seconds']=time.monotonic()-tool_start;tool_seconds+=record['evaluation_seconds']
        record['status']=evaluated['status'];record['coverage']=evaluated['coverage']
        record['syntax_status']=evaluated['syntax']['status']
        record['lab_status']=evaluated.get('lab',{}).get('status')
        record['evaluation']=str(out/'evaluation/result.json')
        if ready!=lab.source_hashes():raise RuntimeError('Source inputs/oracles/references changed during trial')
    except ModelOutputError as exc:
        record['status']='fail';record['errors'].append({'device':None,'property':'model_output','expected':'complete safe JSON configs',
                'observed':str(exc),'evidence':[str(out/'raw-response.json')],'status':'fail'})
    except (LocalAPIError,lab.LabError,OSError,ValueError,RuntimeError) as exc:
        record['status']='environment_error';record['errors'].append({'device':None,'property':'pilot_environment','expected':'available local model/evaluator',
                'observed':str(exc),'evidence':[str(out)],'status':'environment_error'})
    finally:
        for name in (*metric_snapshot({})[0],'llm_seconds'):
            if record[name] is None:record['unavailable'].setdefault(name,'No complete API metric available; not replaced with zero')
        if not record['configs_available']:record['unavailable']['configs']='No complete safe parseable router configs; retain raw response/message'
        for tool in ('syntax','lab'):
            if record[tool+'_status'] is None:record['unavailable'][tool]='Not run because an earlier gate failed; no pass inferred'
        record['tool_seconds']=tool_seconds;record['total_seconds']=time.monotonic()-start
        record['timing_notes']='client_latency is HTTP wall time; API durations are server submetrics, not additive to client latency; tool includes initial reset and evaluation; total includes metadata/overhead'
        save(out/'record.json',record)
        print(label,case_id,record['status'],'calls',record['generation_calls'],'evidence',out,flush=True)
    return record


def sequence_exit_code(records, restored):
    if isinstance(restored,dict) or any(r['status']=='environment_error' for r in records):
        return 2
    return 1 if any(r['status']=='fail' for r in records) else 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['smoke','pilot','sequence'])
    args=parser.parse_args();lab.require_root()
    stamp=datetime.now().astimezone().strftime('%Y%m%dT%H%M%S-%f%z');out=ROOT/'runs/one-pass'/stamp;out.mkdir(parents=True)
    client=OllamaClient(SETTINGS['endpoint']);records=[];restored=None
    # Only cases whose reference solution passed both tools are eligible.
    verified=json.loads((ROOT/'reference_configs/verification.json').read_text())
    ready={r['case_id'] for r in verified['sets'] if r['phase']=='solution' and r['syntax']=='pass' and r['lab']=='pass'}
    if not set(CASES).issubset(ready):raise SystemExit('Ready development reference verification missing')
    save(out/'settings.json',SETTINGS)
    try:
        infrastructure_ok=True
        if args.action in ('smoke','sequence'):
            smoke=run_trial(CASES[0],'smoke',out/'smoke-static',client);records.append(smoke)
            infrastructure_ok=smoke['generation_http_success'] and bool(smoke.get('initial_reset'))
        if args.action in ('pilot','sequence') and infrastructure_ok:
            for case_id in CASES:
                record=run_trial(case_id,'pilot',out/case_id,client);records.append(record)
                if not record['generation_http_success']:break
    finally:
        try:restored=clean_base('one-pass-final-restore')
        except (lab.LabError,OSError,ValueError) as exc:restored={'status':'environment_error','error':str(exc)}
        summary={'at':datetime.now().astimezone().isoformat(),'pilot_only':True,'official_evaluation':False,
                 'model':SETTINGS['model'],'records':[str(Path(r['evaluation']).parents[1]/'record.json') if r.get('evaluation') else str(out/('smoke-static' if r['phase']=='smoke' else r['case_id'])/'record.json') for r in records],
                 'outcomes':[{'case_id':r['case_id'],'phase':r['phase'],'status':r['status'],'generation_calls':r['generation_calls']} for r in records],
                 'restored_static_base':restored}
        save(out/'summary.json',summary)
        print('Pilot summary:',out/'summary.json',flush=True)
    return sequence_exit_code(records,restored)


if __name__=='__main__':sys.exit(main())
