"""Live startup/resume guard smoke. Real Batfish API and lab restores, no solver/model.
Only synthesis is a labelled fixture reusing a saved B0 candidate. Not evaluation data.
During live smoke the pinned Batfish container is stopped under the lab lock, and
always restarted/queried in finally. Root required. Prepare creates an immutable plan.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch
from prepare_evaluator_resolution import ROOT,PRIMARY,read,save,sha,hashes
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
from replay_dev_env_audit import check_other_runners,code_hashes
from replay_official_evaluator import protected
from batfish_health import pinned_container
import run_benchmark as runner

REAL_RUN=subprocess.run


class NoModel:
    def __init__(self,*args):pass
    def request(self,*args,**kwargs):raise AssertionError('No model/API call allowed')
    def chat_once(self,*args,**kwargs):raise AssertionError('No generation allowed')


def command(args,path):
    p=REAL_RUN(args,capture_output=True,text=True,timeout=45)
    save(path,{'command':args,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr});p.check_returncode();return p


def ready(out):
    deadline=time.monotonic()+120;i=0
    while True:
        try:return require_batfish(ROOT,out/f'attempt-{i}')
        except RuntimeError:
            if time.monotonic()>deadline:raise
            i+=1;time.sleep(2)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare-only',action='store_true');p.add_argument('--plan',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.prepare_only==bool(a.plan):p.error('Choose prepare-only or plan')
    out=a.out.resolve()
    if out.exists():p.error('New output required; no resume')
    with acquire(ROOT) as lock:
        check_other_runners();config=read(ROOT/'configs/batfish.json');container=pinned_container(config)
        if a.prepare_only:
            out.mkdir(parents=True);require_batfish(ROOT,out/'readiness')
            save(out/'plan.json',{'protected':protected(),'code_hashes':code_hashes(),'container_id':container['Id'],'interpreter':sys.executable,'scope':'startup/resume operational smoke; stop/restart pinned Batfish under lock; saved synthesis fixture, no solver/Qwen; actual evaluator on one saved B0 candidate only'})
            save(out/'summary.json',{'status':'prepared','live_startup_resume_smoke':'not_run'});return 0
        plan=read(a.plan)
        if plan['protected']!=protected() or plan['code_hashes']!=code_hashes() or plan['interpreter']!=sys.executable or plan['container_id']!=container['Id']:p.error('Prepared source/data/index/container/interpreter changed')
        runner.v.lab.require_root();out.mkdir(parents=True);save(out/'plan.json',plan)
        cases=[];error=None;recovery=None
        def argv(directory,resume=False):
            return ['guard-smoke','--split','evaluation','--method','B0','--case','evaluation_path_regression_01','--repeat','3','--input-mode','structured','--reference-evidence','runs/evaluation-controls-official-01/references','--fault-evidence','runs/evaluation-controls-official-01/faults/summary.json','--out',str(directory)]+(['--resume'] if resume else [])
        def invoke(directory,resume=False):
            source=(PRIMARY/'evaluation_path_regression_01-B0-1').resolve();calls=[]
            def run(args,**kwargs):
                if len(args)>1 and Path(args[1]).name=='synet_pilot.py':
                    calls.append('saved_candidate_fixture_no_solver');dest=Path(args[args.index('--out')+1]);dest.mkdir()
                    shutil.copytree(source/'candidate',dest/'candidate')
                    record=read(source/'record.json');assert record['status']=='verification_pending';record['operational_smoke_fixture']='reused saved synthesis record/candidate; no new solver or cost measurement'
                    save(dest/'record.json',record)
                    command(['docker','stop','--time','10','a1-batfish'],directory.parent/'mid-trial-stop.json')
                    return SimpleNamespace(returncode=0)
                return REAL_RUN(args,**kwargs)
            with patch.object(sys,'argv',argv(directory,resume)),patch.object(runner,'acquire',return_value=lock),patch.object(runner,'OllamaClient',NoModel),patch.object(runner.subprocess,'run',side_effect=run):
                exit_code=runner.main()
            results=read(directory/'results.json');stop=read(directory/'infrastructure-stop.json');rest=read(directory/'restore.json');triangle=Path(rest['restored']);assert read(triangle/'summary.json')['status']=='pass'
            six_candidates=sorted((ROOT/'runs/sixrouter/evidence').glob('*-six-destroy'));six=six_candidates[-1]
            deep=[]
            for d in [six,triangle]:
                summary=read(d/'summary.json');commands=[read(f) for f in d.glob('*command.json')];assert summary['status']=='pass' and all(c['returncode']==0 for c in commands)
                deep.append({'summary':str(d/'summary.json'),'status':'pass','commands':len(commands)})
            assert exit_code==2 and not (directory/'evaluation_path_regression_01-B0-2').exists()
            if resume:
                assert len(calls)==1 and len(results)==2 and stop['stage']=='after_trial'
                assert results[0]==read(PRIMARY/'evaluation_path_regression_01-B0-0/summary.json')
                report=read(directory/'evaluation_path_regression_01-B0-1/verification/batfish/report.json')
                assert any(c['property']=='batfish_environment' and 'Connection refused' in str(c['observed']) for c in report['checks'])
                health=list(directory.glob('health-*/query/report.json'));assert len(health)==1 and read(health[0])['status']=='pass' and read(health[0])['euid']==0
            else:assert not calls and not results and stop['stage']=='before_trial'
            return {'scenario':'resume_real_query_then_actual_transport_outage' if resume else 'fresh_start_unavailable_before_trial','assertion_pass':True,'exit_code':exit_code,'result_count':len(results),'synthesis_fixture_calls':len(calls),'solver_model_calls':0,'incident':str(directory/'infrastructure-stop.json'),'restore':deep}
        try:
            require_batfish(ROOT,out/'initial-readiness')
            command(['docker','stop','--time','10','a1-batfish'],out/'startup-stop.json')
            cases.append(invoke(out/'fresh-start'))
            command(['docker','start','a1-batfish'],out/'between-start.json');ready(out/'between-readiness')
            directory=out/'resume';command([sys.executable,str(ROOT/'scripts/run_benchmark.py'),*argv(directory)[1:],'--manifest-only'],out/'resume-manifest-command.json')
            seed=directory/'evaluation_path_regression_01-B0-0';seed.mkdir();save(seed/'summary.json',read(PRIMARY/'evaluation_path_regression_01-B0-0/summary.json'))
            cases.append(invoke(directory,True))
        except Exception as exc:error=f'{type(exc).__name__}: {exc}'
        finally:
            try:
                command(['docker','start','a1-batfish'],out/'final-start.json');recovery=ready(out/'final-readiness')
            except Exception as exc:error=(error or '')+'; recovery: '+str(exc)
            integrity=protected()==plan['protected'] and code_hashes()==plan['code_hashes']
            ok=error is None and len(cases)==2 and recovery is not None and integrity
            save(out/'summary.json',{'status':'pass' if ok else 'blocked','first_error':error,'scenarios':cases,'final_Batfish_recovery':recovery,'protected_and_code_unchanged':integrity,'scope':'live guard smoke with real API outage; fixture synthesis only; no model/solver; not official benchmark results'})
            print('SUMMARY',out/'summary.json','pass' if ok else 'blocked',flush=True)
        return 0 if ok else 2

if __name__=='__main__':sys.exit(main())
