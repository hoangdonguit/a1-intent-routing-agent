"""Real reference checks on sequential clean labs. No model calls."""
import argparse,json,sys,subprocess
from pathlib import Path
from benchmark_evaluator import ROOT,evaluate,v,dump
from a1_intent_routing.run_lock import acquire
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--split',choices=['dev','evaluation'],default='dev');p.add_argument('--case',nargs='*');p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--fail-fast',action='store_true');a=p.parse_args();lock=acquire(ROOT);v.lab.require_root();a.out=a.out.resolve()
if a.out.exists() and not a.resume:p.error('Output exists')
a.out.mkdir(parents=True,exist_ok=True);records=[]
try:
 for e in json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries']:
  if e['split']!=a.split or a.case and e['case_id'] not in a.case:continue
  out=a.out/e['case_id']
  if out.exists():
   if (out/'result.json').exists():records.append(json.loads((out/'result.json').read_text()));continue
   p.error('Incomplete trial retained; new output required')
  result=evaluate(e['case_id'],a.split,ROOT/e['path']/'reference',out);records.append(result);print(e['case_id'],result['status'],flush=True)
  if a.fail_fast and result['status']!='pass':break
finally:
 subprocess.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],check=True,timeout=180)
 session=v.lab.Session('benchmark-final-restore');v.lab.destroy(session);v.lab.deploy(session);session.finish('pass','restored triangle3 static base')
 dump(a.out/'summary.json',{'records':[{'case_id':r['case_id'],'status':r['status']} for r in records],'scope':'references only; separate fault controls required'})

sys.exit(2 if any(r['status']=='environment_error' for r in records) else int(any(r['status']!='pass' for r in records)))
