"""Real lab acceptance of three predeclared static diagnostic candidates plus independent controls."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'ops'))
from dev_remediation_pilot import read,save,sha,fault_assertion
from benchmark_evaluator import evaluate,v
from benchmark_faults import mutate
from run_dev_readiness import source_files,reference_assertion
from a1_intent_routing.run_lock import acquire
SOURCE=ROOT/'runs/static-endpoints-probe-20261118'
OUT=ROOT/'runs/routing-remediation-lab-20261118'


def prepare():
    first=read(SOURCE/'summary.json')
    if first.get('first_error') or len(first['records'])!=3:raise RuntimeError('Incomplete diagnostics; inspect before lab')
    if OUT.exists():raise RuntimeError('Preserve existing lab workflow')
    OUT.mkdir();entries=[];inputs=[]
    manifest=read(ROOT/'data/benchmark/manifest.json')['entries']
    for cid in ('dev_static_01','dev_ebgp_prefix_01'):
        case=ROOT/next(e['path'] for e in manifest if e['split']=='dev' and e['case_id']==cid)
        for kind in ('reference','fault'):
            directory=OUT/'controls'/f'{cid}-{kind}'
            directory.parent.mkdir(exist_ok=True)
            target=None
            if kind=='reference':shutil.copytree(case/'reference',directory)
            else:target=mutate(case,read(case/'public.json'),directory)
            entries.append({'case_id':cid,'label':cid+'-'+kind,'configs':str(directory),'kind':kind,'target':target});inputs.extend(directory.glob('*.conf'))
    source_plan=read(SOURCE/'plan.json')
    for name,digest in source_plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Model probe source drift: '+name)
    for row in first['records']:
        cid=row['case_id'];endpoint=SOURCE/row['label'];record=read(endpoint/'record.json')
        import json
        configs=json.loads(read(endpoint/'raw-response.json')['message']['content'])['configs']
        if any((endpoint/'candidate'/(n+'.conf')).read_text()!=text for n,text in configs.items()):raise RuntimeError('Model raw/config differs')
        if {p.name:sha(p) for p in (endpoint/'candidate').glob('*.conf')}!=record['candidate_sha256']:raise RuntimeError('Final candidate changed')
        inputs.extend([endpoint/'record.json',endpoint/'raw-response.json',endpoint/'request.json',*sorted((endpoint/'candidate').glob('*.conf'))])
        entries.append({'case_id':cid,'label':row['label'],'configs':str(endpoint/'candidate'),'kind':'model','repair_index':record['repair_index']})
    disputed=ROOT/'runs/dev-task-aware-controlled-20261118/dev_ebgp_prefix_01-A2-0/round-1'
    entries.append({'case_id':'dev_ebgp_prefix_01','label':'bgp01-disputed-saved','configs':str(disputed/'candidate'),'kind':'disagreement_audit'})
    inputs.extend([disputed/'record.json',*sorted((disputed/'candidate').glob('*.conf')),SOURCE/'summary.json',SOURCE/'plan.json'])
    files=[*source_files(),*inputs,Path(__file__).resolve(),ROOT/'ops/run_dev_readiness.py']
    save(OUT/'plan.json',{'scope':'4 independent reference/fault controls + all3predeclared static model candidates + 1 unchanged disputed BGP candidate; no generation/retry/best-of or official regrade',
         'entries':entries,'source_sha256':{str(p):sha(p) for p in files}})


def health_under_lock(output):
    # Parent owns experiment.lock. --query never acquires it; --start does.
    subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query',
                    '--out',str(output/'health')],check=True,cwd=ROOT,timeout=60)


def prepare_recovery(out):
    old=read(OUT/'plan.json');summary_path=OUT/'replay/summary.json';summary=read(summary_path)
    if out.resolve()==OUT.resolve() or out.exists():raise RuntimeError('Use a new recovery output; preserve original attempt')
    if summary['records'] or summary['model_evaluated'] or summary['model_calls']:
        raise RuntimeError('Recovery only allowed before any candidate evaluation')
    if len(summary['restore'])!=2 or any(x.get('exit_code')!=0 for x in summary['restore']):
        raise RuntimeError('Previous restore incomplete')
    health_report=read(OUT/'replay/health/report.json')
    if 'Another experiment/reference runner holds' not in health_report.get('error',''):
        raise RuntimeError('Unexpected source incident; audit separately')
    controller=str(Path(__file__).resolve());before=old['source_sha256'].get(controller)
    if before is None:raise RuntimeError('Original controller hash missing')
    for name,digest in old['source_sha256'].items():
        if name!=controller and sha(name)!=digest:raise RuntimeError('Recovery grading/input drift: '+name)
    plan=dict(old);plan['source_sha256']=dict(old['source_sha256'],**{controller:sha(controller)})
    evidence=[OUT/'plan.json',summary_path,OUT/'replay/health/report.json']
    plan['recovery']={'reason':'Parent-held lock conflicted with health --start; use lock-free --query under parent lock',
       'source_run':str(OUT),'candidate_evaluations_before_recovery':0,
       'controller_delta':{'before':before,'after':sha(controller),'scope':'operations only; grader and all candidate bytes unchanged'},
       'evidence_sha256':{str(p):sha(p) for p in evidence}}
    out.mkdir(parents=True);save(out/'plan.json',plan)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();out=a.out.resolve()
    if a.action=='prepare':
        if out==OUT:prepare()
        else:prepare_recovery(out)
    plan=read(out/'plan.json')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Frozen calibration input changed: '+name)
    for name,digest in plan.get('recovery',{}).get('evidence_sha256',{}).items():
        if sha(name)!=digest:raise RuntimeError('Recovery incident evidence changed: '+name)
    print('Verified8entries:4controls,3model candidates,1disagreement audit. No generation.',flush=True)
    if a.action!='run':return
    v.lab.require_root()
    with acquire(ROOT):
        output=out/'replay';output.mkdir(exist_ok=False);rows=[];failure=None;restore=[]
        try:
            health_under_lock(output)
            for entry in plan['entries']:
                result=evaluate(entry['case_id'],'dev',Path(entry['configs']),output/entry['label'])
                row={**entry,'status':result['status'],'result':str(output/entry['label']/'result.json'),'disagreements':len(result.get('disagreements',[]))}
                if entry['kind']=='reference':row['control_assertion']=reference_assertion(result)
                elif entry['kind']=='fault':row['control_assertion']=fault_assertion(result,entry['target'])['assertion_pass']
                rows.append(row);save(output/'progress.json',rows);print(entry['label'],result['status'],'disagreements',row['disagreements'],'control',row.get('control_assertion'),flush=True)
                if row.get('control_assertion') is False:raise RuntimeError('Independent control failed; stop')
                if entry['kind']=='model' and result['status']=='environment_error':raise RuntimeError('Model endpoint environment/disagreement failure retained; stop')
        except Exception as exc:
            failure=f'{type(exc).__name__}: {exc}';print('BLOCKED',failure,flush=True)
        finally:
            for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                try:
                    code=subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],cwd=ROOT,timeout=600).returncode
                    restore.append({'script':script,'exit_code':code})
                except Exception as exc:restore.append({'script':script,'error':str(exc)})
            save(output/'summary.json',{'records':rows,'first_error':failure,'restore':restore,'model_calls':0,'scope':plan['scope'],'model_full_pass':sum(x['kind']=='model' and x['status']=='pass' for x in rows),'model_evaluated':sum(x['kind']=='model' for x in rows),'unresolved_disagreement_entries':[x['label'] for x in rows if x['disagreements']],'note':'Exit0 means workflow completed, not that every candidate passed or every disagreement was resolved'})
        return int(bool(failure) or any(x.get('exit_code')!=0 for x in restore))


if __name__=='__main__':raise SystemExit(main())
