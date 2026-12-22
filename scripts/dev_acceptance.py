"""Sequential real dev references, targeted faults and guarded B0/B1/A1/A2 pilot. Terminal sudo."""
import argparse,json,subprocess,sys,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.agent import save
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--vietnamese-pilot',action='store_true');p.add_argument('--parent-run',type=Path);a=p.parse_args()
if __import__('os').geteuid()!=0:p.error('Run in terminal with sudo; Containerlab requires root')
a.out=a.out.resolve()
if a.out.exists() and not a.resume:p.error('Output exists; do not overwrite')
a.out.mkdir(parents=True,exist_ok=True)
files=sorted(path for folder in ('src','scripts','configs','prompts','tools','topologies','data/benchmark') for path in (ROOT/folder).rglob('*') if path.is_file() and '__pycache__' not in str(path))
manifest={'schema_version':2,'split':'dev','parent_run':str(a.parent_run.resolve()) if a.parent_run else None,'retry_policy':'no automatic retry; new run after diagnosed code fix keeps parent evidence','hashes':{str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in files},'vietnamese_pilot':a.vietnamese_pilot,'verify_only':a.verify_only}
manifest_path=a.out/'workflow-manifest.json'
if manifest_path.exists():
 if json.loads(manifest_path.read_text())!=manifest:p.error('Source/data/settings changed; use a new output linked by --parent-run')
else:
 if a.resume:p.error('Previous workflow has no compatible manifest; use new --out with --parent-run')
 save(manifest_path,manifest)

def stage(name,script,args,summary):
 record=a.out/f'{name}.json';target=a.out/summary
 if record.exists():
  old=json.loads(record.read_text())
  if target.exists():return old
  raise RuntimeError('Incomplete stage retained: '+name+'; use a new workflow directory after diagnosis')
 command=[sys.executable,str(ROOT/'scripts'/script),*map(str,args)]
 started=time.monotonic()
 with (a.out/f'{name}.log').open('x') as log:
  result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
 row={'command':command,'exit_code':result.returncode,'seconds':time.monotonic()-started,'summary':str(target)};save(record,row)
 print(name,'exit',result.returncode,'log',a.out/f'{name}.log',flush=True)
 if not target.exists():raise RuntimeError('Stage did not create summary: '+name)
 return row

try:
 refs=a.out/'references';stage('references','benchmark_lab.py',['--split','dev','--out',refs,'--fail-fast'],'references/summary.json')
 reference_results=json.loads((refs/'summary.json').read_text())['records']
 if len(reference_results)!=8 or any(r['status']!='pass' for r in reference_results):raise RuntimeError('Development reference verification incomplete/failed; keep logs, no model generation')
 faults=a.out/'faults';stage('faults','benchmark_faults.py',['--split','dev','--lab','--out',faults],'faults/summary.json')
 if json.loads((faults/'summary.json').read_text()).get('all_assertions_pass') is not True:raise RuntimeError('Fault controls failed; no model generation')
 # Diagnose the exact frozen candidate from the old default-route misclassification.
 candidate=ROOT/'runs/experiments/dev-structured-pilot-01/dev_static_01-A2-0/round-2/candidate'
 if candidate.is_dir():stage('legacy-default-candidate-recheck','benchmark_evaluator.py',['--case','dev_static_01','--configs',candidate,'--out',a.out/'legacy-candidate-recheck'],'legacy-candidate-recheck/result.json')
 if not a.verify_only:
  arguments=['--split','dev','--method','B0','B1','A1','A2','--input-mode','structured','--repeat','1','--reference-evidence',refs,'--fault-evidence',faults/'summary.json','--out',a.out/'structured-pilot']
  stage('structured-pilot','run_benchmark.py',arguments,'structured-pilot/results.json')
  if len(json.loads((a.out/'structured-pilot/results.json').read_text()))!=32:raise RuntimeError('Structured pilot incomplete; retain all errors')
  if a.vietnamese_pilot:
   arguments=['--split','dev','--method','B1','A1','A2','--input-mode','vietnamese','--repeat','1','--reference-evidence',refs,'--fault-evidence',faults/'summary.json','--out',a.out/'vietnamese-pilot']
   stage('vietnamese-pilot','run_benchmark.py',arguments,'vietnamese-pilot/results.json')
   if len(json.loads((a.out/'vietnamese-pilot/results.json').read_text()))!=24:raise RuntimeError('Vietnamese pilot incomplete; retain all errors')
 save(a.out/'workflow.json',{'status':'completed','scope':'dev only','references':str(refs/'summary.json'),'faults':str(faults/'summary.json'),'pilot_requested':not a.verify_only,'vietnamese_requested':a.vietnamese_pilot,'note':'Model failures/unsupported remain recorded; completed workflow is not all-method success'})
except Exception as exc:
 save(a.out/'workflow.json',{'status':'blocked','error':str(exc),'note':'Original failures retained, no automatic retries or best-of selection'});print(str(exc),flush=True);sys.exit(2)

finally:
 # Leave the two project labs in a documented neutral state even on verify-only/error.
 with (a.out/'workflow-restore.log').open('a') as log:
  first=subprocess.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],stdout=log,stderr=log)
  second=subprocess.run([sys.executable,str(ROOT/'scripts/lab.py'),'reset'],stdout=log,stderr=log)
 save(a.out/'restore.json',{'six_destroy_exit':first.returncode,'triangle_reset_exit':second.returncode})
 if first.returncode or second.returncode:
  save(a.out/'workflow-restore-error.json',{'status':'environment_error','reason':'Project lab restore failed; see workflow-restore.log'});sys.exit(2)
