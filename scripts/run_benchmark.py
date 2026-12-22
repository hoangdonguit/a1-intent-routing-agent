"""32-case experiment runner. Live runs require independently verified reference evidence."""
import argparse,hashlib,importlib.util,json,subprocess,sys,time
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.agent import trajectory,save
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.evaluator_health import require_batfish,batfish_incident
from a1_intent_routing.context import ContextGuard,EXPLICIT_REPAIR_INSTRUCTION
from a1_intent_routing.recipes import recipe_request
from a1_intent_routing.benchmark import model_request,effective_settings,select_prompt
from a1_intent_routing.ollama_client import OllamaClient
from benchmark_evaluator import evaluate,v
spec=importlib.util.spec_from_file_location('pinned_model',ROOT/'scripts/one_pass_pilot.py');pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
SETTINGS=json.loads((ROOT/'configs/experiment-v2.json').read_text())

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def recipe_readiness_evidence(root,version):
 recipe=json.loads((root/'configs'/f'{version}.json').read_text())
 audit_path=root/recipe['readiness_audit'];audit=json.loads(audit_path.read_text())
 evidence={**audit['reference_evidence_sha256'],**audit['readiness_evidence_sha256'],str(audit_path):sha(audit_path)}
 for name,digest in evidence.items():
  if sha(Path(name))!=digest:raise ValueError('Recipe readiness evidence changed: '+name)
 return evidence


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--split',choices=['dev','evaluation'],required=True);p.add_argument('--method',nargs='+',choices=['B0','B1','A1','A2'],required=True);p.add_argument('--case',nargs='*');p.add_argument('--repeat',type=int,choices=[1,2,3],default=3);p.add_argument('--input-mode',choices=['structured','vietnamese'],required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--output-budget',type=int,help='Per-run num_predict and context output reserve; default from experiment-v2.json');p.add_argument('--context-window',type=int,help='Per-run num_ctx; recorded in manifest, never changes global config');p.add_argument('--generation-timeout',type=int,help='Per-call HTTP deadline in seconds; recorded per run, default retained');p.add_argument('--prompt-version',choices=['frr-system-v1','frr-system-v2-ebgp-syntax','frr-system-v3-positive-grammar','frr-system-v4-explicit-policy'],default='frr-system-v1',help='Versioned system prompt; default retains the original prompt');p.add_argument('--task-recipe',choices=['task-aware-dev-v1']);p.add_argument('--resume',action='store_true');p.add_argument('--manifest-only',action='store_true');p.add_argument('--reference-evidence',type=Path);p.add_argument('--fault-evidence',type=Path);a=p.parse_args()
 try:
  settings=effective_settings(SETTINGS,a.output_budget,a.context_window)
  if a.generation_timeout is not None:
   if a.generation_timeout<=0:raise ValueError('Generation timeout must be positive')
   settings['generation_timeout_seconds']=a.generation_timeout
  system_prompt,prompt_selection,prompt_variants=select_prompt(ROOT,a.prompt_version)
 except ValueError as exc:p.error(str(exc))
 if 'B0' in a.method and a.input_mode!='structured':p.error('B0 has no Vietnamese parser; use structured mode')
 all_entries=json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries'];entries=[e for e in all_entries if e['split']==a.split and (not a.case or e['case_id'] in a.case)]
 if not entries or a.case and set(a.case)!={e['case_id'] for e in entries}:p.error('Unknown cases/split')
 prepared={};recipe_metadata={}
 if a.task_recipe:
  if a.split!='dev' or a.input_mode!='vietnamese' or a.prompt_version!='frr-system-v1':p.error('Task recipe is dev Vietnamese only; do not override its per-group prompts')
  try:
   for entry in entries:
    public,topology,request,metadata=recipe_request(ROOT,entry['case_id'],a.split,a.input_mode,settings,a.task_recipe)
    prepared[entry['case_id']]=(public,topology,request);recipe_metadata[entry['case_id']]=metadata
  except ValueError as exc:p.error(str(exc))
 files=sorted(p for folder in ('src','scripts','prompts','configs','schemas','tools','topologies','data/benchmark') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p))
 manifest={'schema_version':2,'split':a.split,'methods':a.method,'cases':[e['case_id'] for e in entries],'input_mode':a.input_mode,'repeats':a.repeat,'model':settings['model'],'settings':settings,'prompt_hash':prompt_selection['sha256'],'prompt_selection':prompt_selection,'prompt_variants':prompt_variants,'hashes':{str(p.relative_to(ROOT)):sha(p) for p in files},'repair_budget':5,'milestones':[1,3,5],'timeouts_seconds':{'generation':settings['generation_timeout_seconds'],'solver':120,'convergence':60},'tools':{'batfish':json.loads((ROOT/'configs/batfish.json').read_text()),'frr':json.loads((ROOT/'labs/triangle3/images.lock.json').read_text()),'synet':json.loads((ROOT/'configs/synet.json').read_text()),'tokenizer':json.loads((ROOT/'configs/tokenizer.json').read_text())},'seed':{'qwen':539,'synet':539},'retry':'none; explicit infrastructure rerun in new run directory linked to original trial; preserve both; do not select best','coverage':'B0 static subset; B1/A1/A2 common required syntax+Batfish+lab','reference_evidence':str(a.reference_evidence) if a.reference_evidence else None,'fault_evidence':str(a.fault_evidence) if a.fault_evidence else None}
 if a.task_recipe:
  manifest.update(task_recipe=a.task_recipe,base_prompt_version=a.prompt_version,case_recipes=recipe_metadata,
                  feedback_contract='explicit-a2-v2; A1 remains literal FAIL, B1 no feedback',
                  readiness_evidence_sha256=recipe_readiness_evidence(ROOT,a.task_recipe),
                  timing_scope='trial_total_seconds excludes pre-trial Batfish readiness health and run startup; model/tool/trajectory costs recorded separately')
  manifest['prompt_selection']={'version':a.task_recipe,'path':'configs/'+a.task_recipe+'.json','sha256':sha(ROOT/'configs'/f'{a.task_recipe}.json')}
  manifest['prompt_hash']=manifest['prompt_selection']['sha256']
 a.out=a.out.resolve()
 if a.out.exists():
  if not a.resume:p.error('Output exists; no overwrite')
  if json.loads((a.out/'manifest.json').read_text())!=manifest:p.error('Resume manifest mismatch')
 else:a.out.mkdir(parents=True);save(a.out/'manifest.json',manifest)
 if a.manifest_only:print(a.out/'manifest.json');return 0
 # No LLM generation before reference and fault evidence have been verified.
 for entry in entries:
  path=None if a.reference_evidence is None else a.reference_evidence/entry['case_id']/'result.json'
  if path is None or not path.is_file():p.error('Missing real reference evidence for '+entry['case_id'])
  r=json.loads(path.read_text())
  if r.get('status')!='pass' or not {'syntax_checker','batfish_verifier','lab_ping_tester'}.issubset({x['tool'] for x in r.get('reports',[])}):p.error('Reference is not verified by all three tools: '+entry['case_id'])
 if a.fault_evidence is None or not a.fault_evidence.is_file():p.error('Missing independently verified fault-control summary')
 faults=json.loads(a.fault_evidence.read_text())
 if faults.get('split')!=a.split or not {e['case_id'] for e in entries}.issubset({e['case_id'] for e in faults.get('entries',[])}) or faults.get('all_assertions_pass') is not True or not {'syntax','batfish','lab'}.issubset(set(faults.get('coverage',[]))):p.error('Fault coverage not verified by real required tools')
 lock=acquire(ROOT)
 v.lab.require_root();client=OllamaClient(settings['endpoint']);records=[]
 try:
  for entry in entries:
   cid=entry['case_id']
   for repeat in range(a.repeat):
    for method in a.method:
     out=a.out/f'{cid}-{method}-{repeat}'
     if out.exists():
      if (out/'summary.json').is_file():records.append(json.loads((out/'summary.json').read_text()));print('resume skip',out,flush=True);continue
      p.error('Incomplete trial preserved: '+str(out))
     if a.task_recipe:
      drift=[name for name,digest in manifest['hashes'].items() if not (ROOT/name).is_file() or sha(ROOT/name)!=digest]
      drift += [name for name,digest in manifest['readiness_evidence_sha256'].items() if not Path(name).is_file() or sha(Path(name))!=digest]
      if drift:
       save(a.out/'infrastructure-stop.json',{'status':'environment_error','stage':'source_freeze','paths':drift,'action':'stop before another generation; preserve all completed trials'})
       print('BLOCKED source changed before next trial',drift[:3],flush=True);return 2
     try:require_batfish(ROOT,a.out/f'health-{cid}-{method}-{repeat}-{time.time_ns()}')
     except RuntimeError as exc:
      save(a.out/'infrastructure-stop.json',{'status':'environment_error','stage':'before_trial','case_id':cid,'method':method,'repeat':repeat,'error':str(exc),'action':'stop; no generation; preserve completed trials'})
      print('BLOCKED Batfish readiness',str(exc),flush=True);return 2
     print('START',cid,method,repeat,flush=True)
     trial_started=time.monotonic()
     if method=='B0':
      subprocess.run([sys.executable,str(ROOT/'scripts/synet_pilot.py'),'--dataset','benchmark','--split',a.split,'--case',cid,'--out',str(out)],check=True,timeout=180)
      result=json.loads((out/'record.json').read_text())
      if result['status']=='verification_pending':
       start=time.monotonic();ev=evaluate(cid,a.split,out/'candidate',out/'verification');result['verifier_seconds']=time.monotonic()-start;result['evaluation']=ev;result['status']='pass' if ev['status']=='pass' else 'verification_fail' if ev['status']=='fail' else 'environment_error';result['total_seconds']+=result['verifier_seconds']
      save(out/'summary.json',result)
     else:
      pre=a.out/f'preflight-{cid}-{method}-{repeat}';pre.mkdir()
      try:
       pilot.check_model(client,pre)
       model_preflight=json.loads((pre/'model-preflight.json').read_text())
       if hashlib.sha256(model_preflight['show']['template'].encode()).hexdigest()!=json.loads((ROOT/'configs/tokenizer.json').read_text())['ollama_template_sha256']:raise RuntimeError('Pinned tokenizer template does not match model')
      except Exception as exc:
       out.mkdir();result={'status':'environment_error','method':method,'generation_calls':0,'repair_count':0,'stop_reason':'preflight_failed','error':str(exc),'case_id':cid,'task_group':entry['task_group'],'repeat':repeat,'input_mode':a.input_mode};save(out/'summary.json',result);records.append(result);print('BLOCKED',cid,method,str(exc),flush=True);return 2
      if a.task_recipe:public,t,request=deepcopy(prepared[cid])
      else:public,t,request=model_request(ROOT,cid,a.split,a.input_mode,settings,system_prompt=system_prompt)
      result=trajectory(method,request,[n.name for n in t.nodes if n.kind=='router'],client,lambda c,o:evaluate(cid,a.split,c,o),out,timeout=settings['generation_timeout_seconds'],context_guard=ContextGuard(ROOT),feedback_instruction=EXPLICIT_REPAIR_INSTRUCTION if a.task_recipe else None)
     result.update(case_id=cid,task_group=entry['task_group'],repeat=repeat,input_mode=a.input_mode,trial_total_seconds=time.monotonic()-trial_started,experiment_version='proposal-aligned-v2');save(out/'summary.json',result);records.append(result)
     incident=batfish_incident(result)
     if incident:
      save(a.out/'infrastructure-stop.json',{'status':'environment_error','stage':'after_trial','case_id':cid,'method':method,'repeat':repeat,'incident':incident,'action':'stop; preserve terminal environment_error; do not retry'})
      print('BLOCKED Batfish service incident; no next trial',flush=True);return 2
 finally:
  restored=None
  try:
   subprocess.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],check=True,timeout=180)
   restored=pilot.clean_base('benchmark-experiment-final-restore')
  except Exception as exc:restored={'status':'environment_error','error':str(exc)}
  save(a.out/'restore.json',{'restored':restored});save(a.out/'results.json',records)
 if isinstance(restored,dict) or any(r['status'] in ('environment_error','unsupported','solver_timeout','adapter_error') for r in records):return 2
 return int(any(r['status'] in ('fail','verification_fail','solver_unsat') for r in records))
if __name__=='__main__':sys.exit(main())
