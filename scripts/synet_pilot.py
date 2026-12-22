"""Run pinned SyNET static subset; unsupported and all failures remain recorded."""
import argparse,json,subprocess,sys,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.one_pass import load_public_case
from a1_intent_routing.synet import encode,render,Unsupported,AdapterError,COMMIT
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',required=True);p.add_argument('--dataset',choices=['legacy','benchmark'],default='legacy');p.add_argument('--split',choices=['dev','evaluation'],default='dev');p.add_argument('--out',type=Path,required=True);p.add_argument('--checkout',type=Path,default=ROOT/'runs/dependencies/synet-v2');a=p.parse_args()
a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False);start=time.monotonic();record={'case_id':a.case,'method':'B0','input_mode':'structured','commit':COMMIT,'tokens':'not_applicable','status':None,'solver_seconds':None,'adapter_seconds':None}
def save(name,value):(a.out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
try:
 if a.dataset=='benchmark':
  from a1_intent_routing.benchmark import load_public
  wrapper,case,t,base=load_public(ROOT,a.case,a.split);public=wrapper['specification']
 else:
  case,t,base=load_public_case(ROOT,a.case)
  public=json.loads((ROOT/f'data/structured/{a.case}.json').read_text())
 before=time.monotonic();facts,req,mapping=encode(t,public,base);record['adapter_seconds']=time.monotonic()-before
 (a.out/'topology.logic').write_text(facts);(a.out/'requirements.logic').write_text(req);save('mapping.json',mapping)
 checkout=a.checkout.resolve()
 record['checkout_diff_sha256']=hashlib.sha256(subprocess.check_output(['git','-C',str(checkout),'diff','--binary'])).hexdigest()
 record['dependency_lock_sha256']=hashlib.sha256((ROOT/'tools/synet/requirements.lock.txt').read_bytes()).hexdigest()
 record['image_id']=subprocess.check_output(['docker','image','inspect','a1-synet:py27-z3-4.8.5','--format','{{.Id}}'],text=True).strip()
 if subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()!=COMMIT:raise AdapterError('Checkout commit mismatch')
 command=['docker','run','--rm','--name','a1-synet-dev','--network','none','-e','A1_MODEL_JSON=/output/model.json','-e','PYTHONHASHSEED=539','-v',str(checkout)+':/synet','-v',str(a.out)+':/output',record['image_id'],'-i','/output/topology.logic','-r','/output/requirements.logic','-m','static','--seed','539','-u','5'];record['seed']=539;record['unrolling_limit']=5;record['command']=command
 before=time.monotonic()
 with (a.out/'solver.log').open('w') as log:
  try:code=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=120).returncode
  except subprocess.TimeoutExpired:
   code=124;subprocess.run(['docker','stop','-t','1','a1-synet-dev'],stdout=log,stderr=log)
 record['solver_seconds']=time.monotonic()-before;record['exit_code']=code
 if code==124: record['status']='solver_timeout'
 elif code!=0: record['status']='environment_error'
 elif 'FAILED!!!' in (a.out/'solver.log').read_text():record['status']='solver_unsat'
 elif not (a.out/'model.json').exists():record['status']='adapter_error'
 else:
  before=time.monotonic();configs=render(json.loads((a.out/'model.json').read_text()),mapping,base)
  target=a.out/'candidate';target.mkdir()
  for node,text in configs.items():(target/f'{node}.conf').write_text(text)
  record['adapter_seconds']+=time.monotonic()-before;record['status']='verification_pending'
except Unsupported as exc:record.update(status='unsupported',reason=str(exc))
except (AdapterError,ValueError,KeyError) as exc:record.update(status='adapter_error',reason=str(exc))
except OSError as exc:record.update(status='environment_error',reason=str(exc))
finally:
 record['total_seconds']=time.monotonic()-start;save('record.json',record);print(record)
