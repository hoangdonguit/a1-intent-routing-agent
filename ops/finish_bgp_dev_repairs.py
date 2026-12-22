"""Finish dev BGP02 rounds3–5 only, with frozen code and safe completed-round resume."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_bgp_saved_repair import prepare,source_settings
from a1_intent_routing.context import ContextGuard

CID='dev_ebgp_prefix_02'
SOURCE=ROOT/'runs/bgp-policy-round2-20261117/generation'
FEEDBACK=ROOT/'runs/public-peer-asn-calibration-20261117-02/feedback-manifest.json'
PYTHON=ROOT/'runs/batfish-venv/bin/python'
DRIVER=ROOT/'scripts/dev_bgp_saved_repair.py'


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def validate_freeze(plan):
    for name,digest in plan['source_sha256'].items():
        if sha(Path(name))!=digest:raise RuntimeError('Frozen source/input changed: '+name)


def completed_record(directory,index):
    record=directory/CID/'record.json';summary=directory/'summary.json'
    if not record.is_file() or not summary.is_file():
        raise RuntimeError('Incomplete round retained; audit before any fresh call: '+str(directory))
    s=read(summary);r=read(record)
    if s.get('first_error') or s.get('completed_responses')!=1 or r.get('repair_index')!=index:
        raise RuntimeError('Round is not a complete observed response: '+str(directory))
    if sha(record.parent/'request.json')!=r['request_sha256']:raise RuntimeError('Request hash changed')
    for name,digest in r['candidate_sha256'].items():
        if sha(record.parent/'candidate'/name)!=digest:raise RuntimeError('Candidate hash changed')
    raw=read(record.parent/'raw-response.json')
    if r['candidate_sha256']:
        configs=json.loads(raw['message']['content'])['configs']
        if not all((record.parent/'candidate'/(n+'.conf')).read_text()==text for n,text in configs.items()):
            raise RuntimeError('Candidate differs from raw model response')
    return r


def stop_reason(record):
    evaluation=record['evaluation']
    tools={r['tool']:r['status'] for r in evaluation.get('reports',[])}
    if evaluation.get('gate')=='lab_not_run' and all(tools.get(t)=='pass' for t in ('syntax_checker','protocol_scope','batfish_verifier')):
        return 'awaiting_lab'
    if evaluation['status']=='environment_error':return 'environment_blocked'
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'runs/bgp-remaining-repairs-20261117')
    mode=p.add_mutually_exclusive_group();mode.add_argument('--check',action='store_true');mode.add_argument('--resume',action='store_true')
    a=p.parse_args();a.out=a.out.resolve()
    if a.check:
        branch=prepare(SOURCE,ContextGuard(ROOT),[CID],True,rechecked_feedback=FEEDBACK)[0]
        assert branch['repair_index']==3;source_settings(SOURCE)
        print('Ready: dev BGP02 rounds3–5 maximum, initial+latest feedback; no generation or output created')
        return 0
    if a.resume:
        if not (a.out/'plan.json').is_file():raise RuntimeError('No prepared batch to resume')
        plan=read(a.out/'plan.json');validate_freeze(plan)
    else:
        if a.out.exists():raise RuntimeError('Output exists; use --resume only for complete observed rounds')
        prepare(SOURCE,ContextGuard(ROOT),[CID],True,rechecked_feedback=FEEDBACK);source_settings(SOURCE)
        a.out.mkdir(parents=True)
        files=[Path(__file__).resolve(),FEEDBACK,SOURCE/'plan.json',SOURCE/CID/'record.json',SOURCE/CID/'request.json',SOURCE/CID/'raw-response.json',Path(read(FEEDBACK)['entries'][CID]['result']),*sorted((SOURCE/CID/'candidate').glob('*.conf'))]
        for folder in ('src','scripts','prompts','configs','topologies','data/benchmark/dev'):
            files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p))
        plan={'scope':'Dev continuation only; public-peer scopev2 from round3, earlier evidence unchanged; not a frozen official-method comparison',
              'repair_indices':[3,4,5],'repair_budget':5,'source':str(SOURCE),'first_feedback':str(FEEDBACK),
              'source_sha256':{str(p):sha(p) for p in files}}
        save(a.out/'plan.json',plan)
    rows=[];source=SOURCE;state='budget_exhausted_fail';failure=None;active_round=None;services_started=False
    try:
        for index in plan['repair_indices']:
            active_round=index;validate_freeze(plan);target=a.out/f'round-{index}'
            reused=target.exists()
            if reused and not a.resume:raise RuntimeError('Round output exists: '+str(target))
            if not reused:
                if not services_started:
                    subprocess.run([str(PYTHON),str(ROOT/'scripts/ollama_local.py'),'start'],check=True,cwd=ROOT)
                    services_started=True
                subprocess.run([str(PYTHON),str(ROOT/'scripts/batfish_health.py'),'--start','--out',str(a.out/f'health-round-{index}-{time.time_ns()}')],check=True,cwd=ROOT)
                command=[str(PYTHON),str(DRIVER),'--source',str(source),'--case',CID,'--explicit-repair','--out',str(target)]
                if index==3:command+=['--rechecked-feedback',str(FEEDBACK)]
                log_path=a.out/f'round-{index}-launch-{time.time_ns()}.log'
                print('START repair round',index,'log',log_path,flush=True)
                with log_path.open('x') as log:
                    with subprocess.Popen(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1) as process:
                        for line in process.stdout:
                            print(line,end='',flush=True);log.write(line);log.flush()
                        code=process.wait()
                        if code:raise subprocess.CalledProcessError(code,command)

            record=completed_record(target,index)
            rows.append({'repair_index':index,'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),
                         'metrics':record['metrics'],'record':str(target/CID/'record.json'),'record_sha256':sha(target/CID/'record.json'),'reused_completed_on_resume':reused})
            save(a.out/'progress.json',rows);state=stop_reason(record) or 'budget_exhausted_fail'
            if state in ('awaiting_lab','environment_blocked'):break
            source=target
    except BaseException as exc:
        failure=f'{type(exc).__name__}: {exc}';state='blocked_preserve_partial';raise
    finally:
        save(a.out/'summary.json',{'scope':plan['scope'],'state':state,'completed_rounds':rows,'last_considered_round':active_round,
             'first_error':failure,'full_pass':False,'interpretation':'Offline-ready still requires lab. No model retry for incomplete attempts; original rounds0–2 preserved.'})
    print('FINISHED',state,'summary',a.out/'summary.json',flush=True)
    return 2 if state=='environment_blocked' else 0


if __name__=='__main__':raise SystemExit(main())
