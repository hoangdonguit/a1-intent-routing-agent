"""Regrade a specified group of saved candidates only. Never invokes model/solver.
Groups: B0 (18), B1 (18), agents (40 diagnostic terminal rounds only).
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from prepare_evaluator_resolution import ROOT,PRIMARY,read,save,sha,hashes
from a1_intent_routing.evaluator_health import require_batfish,batfish_incident
from a1_intent_routing.run_lock import acquire
from replay_dev_env_audit import check_other_runners,code_hashes,external_inventory
from replay_official_evaluator import protected


def execute(plan,group,out):
    selected=[r for r in plan['inputs'] if r['method']==group or group=='agents' and r['method'] in ('A1','A2')]
    if len(selected)!=(40 if group=='agents' else 18):raise ValueError('Unexpected exact group size')
    with acquire(ROOT):
        check_other_runners()
        if sha(PRIMARY/'results.json')!=plan['primary_results_sha256'] or sha(ROOT/'.git/index')!=plan['index_sha256']:raise ValueError('Primary/index changed')
        if code_hashes()!=plan['execution_code_hashes'] or protected()!=plan['execution_protected']:raise ValueError('Plan source/data changed; prepare a new plan')
        from benchmark_evaluator import v
        v.lab.require_root();out.mkdir(parents=True,exist_ok=False);save(out/'plan.json',plan)
        before=external_inventory();baseline=protected();rows=[];restore=[];error=None;mutated=False
        try:
            require_batfish(ROOT,out/'root-readiness')
            for item in selected:
                if item['missing_artifacts'] or hashes(item['source'])!=item['candidate_hashes']:raise ValueError('Input missing/changed')
                label=f"{item['case_id']}-{item['method']}-{item['repeat']}"
                if item.get('existing_sensitivity_reusable'):
                    result_path=Path(item['existing_sensitivity_result'])
                    if sha(result_path)!=item['existing_sensitivity_result_sha256'] or hashes(result_path.parent/'configs')!=item['candidate_hashes']:raise ValueError('Existing sensitivity evidence changed')
                    result=read(result_path)
                    rows.append({'parent_trial':label,'case_id':item['case_id'],'method':item['method'],'repeat':item['repeat'],'repair_index':item['terminal_repair_index'],'status':result['status'],'result':str(result_path),'reused_verified_sensitivity':True,'use':'same parent repeat, no new evaluation or primary replacement'})
                    save(out/'partial-results.json',rows);continue
                print('REGRADE',label,flush=True);mutated=True
                directory=out/label;command=[sys.executable,str(ROOT/'scripts/benchmark_evaluator.py'),'--case',item['case_id'],'--split','evaluation','--configs',item['source'],'--out',str(directory)]
                with (out/(label+'.log')).open('w') as log:proc=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=900)
                result=read(directory/'result.json');assert proc.returncode=={'pass':0,'fail':1,'environment_error':2}[result['status']]
                rows.append({'parent_trial':label,'case_id':item['case_id'],'method':item['method'],'repeat':item['repeat'],'repair_index':item['terminal_repair_index'],'status':result['status'],'result':str(directory/'result.json'),'parent_summary':item['parent_summary'],'use':'separate sensitivity; same parent repeat; no primary replacement or inferred repairs'})
                save(out/'partial-results.json',rows)
                if batfish_incident({'evaluation':result}):raise RuntimeError('Batfish incident: stop group without retry')
        except Exception as exc:error=f'{type(exc).__name__}: {exc}'
        finally:
            if mutated:
                for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                    try:
                        proc=subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],capture_output=True,text=True,timeout=600);r={'script':script,'exit_code':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr}
                        for line in proc.stdout.splitlines():
                            if line.startswith('Evidence: '):
                                d=Path(line[10:]);d=d if d.is_absolute() else ROOT/d;r.update(summary=str(d/'summary.json'),deep_status=read(d/'summary.json')['status'])
                        restore.append(r)
                    except Exception as exc:restore.append({'script':script,'exit_code':None,'error':str(exc)})
            integrity={'protected_unchanged':baseline==protected(),'source_configs_unchanged':all(hashes(i['source'])==i['candidate_hashes'] for i in selected)}
            try:integrity['other_resources_unchanged']=before==external_inventory()
            except Exception:integrity['other_resources_unchanged']=False
            completed=not error and len(rows)==len(selected) and len(restore)==2 and all(r.get('exit_code')==0 and r.get('deep_status')=='pass' for r in restore) and all(integrity.values())
            save(out/'summary.json',{'status':'completed' if completed else 'blocked','group':group,'planned':len(selected),'first_error':error,'results':rows,'restore':restore,'integrity':integrity,'scope':'candidate-only sensitivity regrade; completed is not all-candidate pass; no model/solver'})
        return 0 if completed else 2


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--group',choices=['B0','B1','agents'],required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():p.error('New run ID required; no resume/overwrite')
    return execute(read(a.plan),a.group,a.out.resolve())

if __name__=='__main__':sys.exit(main())
