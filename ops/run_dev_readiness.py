"""Freeze and verify 8 independent dev references + 8 seeded faults; no model generation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import fault_assertion
from a1_intent_routing.run_lock import acquire


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def containerlab_runtime(path,root=ROOT):
    parts=path.relative_to(root).parts
    return bool(parts and parts[0]=='labs' and any(part.startswith('clab-') for part in parts[1:-1]))


def source_files(root=ROOT):
    files=[]
    for folder in ('src','scripts','configs','prompts','topologies','data/benchmark','labs'):
        files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not containerlab_runtime(p,root))
    return files


def audited_parent_references(parent,cases):
    old=read(parent/'plan.json');audit={'excluded_runtime':[],'controller_delta':None};evidence={}
    if set(old['cases'])!=set(cases):raise RuntimeError('Parent cases differ')
    for name,digest in old['source_sha256'].items():
        path=Path(name)
        if containerlab_runtime(path):
            audit['excluded_runtime'].append(name);continue
        if path.resolve()==Path(__file__).resolve():
            audit['controller_delta']={'before':digest,'after':sha(path)};continue
        if sha(path)!=digest:raise RuntimeError('Parent grading/input source changed: '+name)
    workflow=read(parent/'workflow.json')
    if any(workflow['restore'].values()) or not any(r['name']=='references' and r['exit_code']==0 for r in workflow['stages']):
        raise RuntimeError('Parent references or restore incomplete')
    summary=parent/'references/summary.json'
    if {r['case_id'] for r in read(summary)['records']}!=set(cases):raise RuntimeError('Parent reference set incomplete')
    paths={summary,parent/'plan.json',parent/'workflow.json'}
    manifest=read(ROOT/'data/benchmark/manifest.json')['entries']
    for cid in cases:
        path=parent/'references'/cid/'result.json';result=read(path)
        if not reference_assertion(result):raise RuntimeError('Parent reference not fully verified: '+cid)
        directory=ROOT/next(e['path'] for e in manifest if e['case_id']==cid and e['split']=='dev')
        actual={p.name:sha(p) for p in (path.parent/'configs').glob('*.conf')}
        expected={p.name:sha(p) for p in (directory/'reference').glob('*.conf')}
        if actual!=expected:raise RuntimeError('Reference config hash differs: '+cid)
        paths.add(path);paths.update((path.parent/'configs').glob('*.conf'))
        for report in result['reports']:
            for check in report['checks']:paths.update(Path(p) for p in check['evidence'])
    evidence={str(p):sha(p) for p in sorted(paths)}
    return {'parent_references':str((parent/'references').resolve()),'parent_source_audit':audit,'reference_evidence_sha256':evidence}


def validate(plan):
    for name,digest in {**plan['source_sha256'],**plan.get('reference_evidence_sha256',{})}.items():
        if sha(Path(name))!=digest:raise RuntimeError('Frozen readiness source changed: '+name)


def reference_assertion(result):
    required={'syntax_checker','protocol_scope','batfish_verifier','lab_ping_tester'}
    tools={r['tool']:r for r in result.get('reports',[])}
    if result.get('status')!='pass' or result.get('disagreements') or not required.issubset(tools):return False
    for name in required:
        report=tools[name]
        if report['status']!='pass' or report.get('unsupported') or not report.get('checks'):return False
        if any(c['status']!='pass' or not c.get('evidence') or not all(Path(p).is_file() for p in c['evidence']) for c in report['checks']):return False
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','check','run'])
    parser.add_argument('--out',type=Path,default=ROOT/'runs/dev-final-readiness-20261117-03')
    parser.add_argument('--parent',type=Path,help='Prepare only: audited exact-input reference evidence to reuse')
    a=parser.parse_args();a.out=a.out.resolve();python=ROOT/'runs/batfish-venv/bin/python'
    if a.action=='prepare':
        if a.out.exists():raise RuntimeError('Output exists; preserve it, no overwrite')
        entries=[e for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['split']=='dev']
        assert len(entries)==8 and all(sum(e['task_group']==g for e in entries)==2 for g in ['static','ospf','ebgp_prefix','path_regression'])
        files=[Path(__file__).resolve(),*source_files()]
        reuse=audited_parent_references(a.parent.resolve(),[e['case_id'] for e in entries]) if a.parent else {}
        a.out.mkdir(parents=True)
        save(a.out/'plan.json',{'freeze_policy':'source-only-exclude-containerlab-runtime-v2','scope':'8dev references verified fresh or exact-input reused + 8 fresh seeded-fault lab controls; zero model calls, not fresh-host acceptance','cases':[e['case_id'] for e in entries],'source_sha256':{str(p):sha(p) for p in files},**reuse})
    plan=read(a.out/'plan.json');validate(plan)
    if a.action!='run':
        print('Ready: frozen 8 references + 8 faults, no model generation; lab run requires terminal sudo')
        return 0
    if os.geteuid()!=0:parser.error('Use sudo with the pinned Python for real lab controls')
    if any((a.out/name).exists() for name in ['references','faults','readiness.json','workflow.json']):
        raise RuntimeError('Readiness stage already exists; inspect and preserve before any new attempt')
    stages=[];failure=None;ready=False;restore=None
    def stage(name,script,args):
        validate(plan)
        logpath=a.out/(name+'.log');command=[str(python),str(ROOT/'scripts'/script),*args]
        print('START',name,'log',logpath,flush=True)
        with logpath.open('x') as log:
            with subprocess.Popen(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1) as process:
                for line in process.stdout:
                    print(line,end='',flush=True);log.write(line);log.flush()
                code=process.wait()
        stages.append({'name':name,'exit_code':code,'log':str(logpath),'command':command});save(a.out/'stages.json',stages)
        if code:raise RuntimeError(name+' failed; preserve results and inspect '+str(logpath))
    try:
        stage('batfish-health','batfish_health.py',['--start','--out',str(a.out/'batfish-health')])
        references=Path(plan['parent_references']) if plan.get('parent_references') else a.out/'references'
        if plan.get('parent_references'):
            print('REUSE 8 references: exact config, source and evidence hashes verified:',references,flush=True)
            stages.append({'name':'references-reused','exit_code':0,'source':str(references)});save(a.out/'stages.json',stages)
        else:
            stage('references','benchmark_lab.py',['--split','dev','--out',str(references),'--fail-fast'])
        reference_rows=read(references/'summary.json')['records']
        if {r['case_id'] for r in reference_rows}!=set(plan['cases']):raise RuntimeError('Incomplete references; no model generation')
        for cid in plan['cases']:
            if not reference_assertion(read(references/cid/'result.json')):raise RuntimeError('Reference did not pass all evidenced tools: '+cid)
        stage('faults','benchmark_faults.py',['--split','dev','--lab','--out',str(a.out/'faults')])
        faults=read(a.out/'faults/summary.json');verified=[]
        if {r['case_id'] for r in faults['entries']}!=set(plan['cases']):raise RuntimeError('Incomplete fault controls')
        for entry in faults['entries']:
            result=read(Path(entry['result']));verified.append(dict(entry,**fault_assertion(result,entry['target'])))
        if not all(r['assertion_pass'] for r in verified):raise RuntimeError('Fault target must be detected by both lab and BF')
        save(a.out/'faults/summary-verified.json',{'split':'dev','entries':verified,'all_assertions_pass':True,'coverage':['syntax','batfish','lab']})
        validate(plan);ready=True
        save(a.out/'readiness.json',{'dev_readiness':True,'reference_pass':8,'fault_assertions_pass':8,'model_calls':0,'scope':plan['scope'],'references_reused':bool(plan.get('parent_references')),'reference_root':str(references),'fault_evidence':str(a.out/'faults/summary-verified.json'),'source_plan_sha256':sha(a.out/'plan.json')})
    except Exception as exc:
        failure=f'{type(exc).__name__}: {exc}';print('BLOCKED',failure,flush=True)
    finally:
        try:
            # Another runner may acquire the project lock between child stages.
            # Do not reset its lab if this workflow was blocked on that lock.
            with acquire(ROOT):
                with (a.out/'final-restore.log').open('x') as log:
                    one=subprocess.run([str(python),str(ROOT/'scripts/six_lab.py'),'destroy'],cwd=ROOT,stdout=log,stderr=log)
                    two=subprocess.run([str(python),str(ROOT/'scripts/lab.py'),'reset'],cwd=ROOT,stdout=log,stderr=log)
                restore={'six_destroy_exit':one.returncode,'triangle_reset_exit':two.returncode}
        except Exception as exc:
            restore={'restore_error':f'{type(exc).__name__}: {exc}'}

        if (a.out/'readiness.json').exists():
            certification=read(a.out/'readiness.json')
            certification['controls_passed']=ready
            certification['dev_readiness']=ready and not any(restore.values())
            certification['restore']=restore
            save(a.out/'readiness.json',certification)
        save(a.out/'workflow.json',{'status':'ready' if ready and not any(restore.values()) else 'blocked','first_error':failure,'restore':restore,'model_calls':0,'stages':stages})
    print('FINISHED','ready' if ready and not any(restore.values()) else 'blocked','summary',a.out/'workflow.json',flush=True)
    return 0 if ready and not any(restore.values()) else 2


if __name__=='__main__':raise SystemExit(main())
