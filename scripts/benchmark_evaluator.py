"""Controlled common evaluator for any materialized benchmark candidate. Terminal sudo."""
import argparse,importlib.util,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.verifiers import Evidence,syntax_checker,lab_ping_tester
from a1_intent_routing.batfish import verify,dump
from a1_intent_routing.evaluation import combine
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.isolation import isolation_changes
spec=importlib.util.spec_from_file_location('benchmark_reset',ROOT/'scripts/verify_dev.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)

def inventory(lab_name):
 rows=[json.loads(s) for s in subprocess.check_output(['docker','ps','-a','--format','{{json .}}'],text=True,timeout=15).splitlines()]
 return {'own':sorted(r['ID'] for r in rows if r['Names'].startswith('clab-'+lab_name+'-')),
         'other':{r['ID']:{k:r[k] for k in ('Names','State','Image')} for r in rows if not r['Names'].startswith('clab-'+lab_name+'-')},
         'networks':sorted(subprocess.check_output(['docker','network','ls','-q'],text=True,timeout=15).split()),
         'routes':json.loads(subprocess.check_output(['ip','-j','route'],text=True,timeout=15))}

def evaluate(cid,split,source,out):
 out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False);started=time.monotonic()
 public,case,t,base=load_public(ROOT,cid,split);ps=public['specification']
 manifest=json.loads((ROOT/'data/benchmark/manifest.json').read_text());entry=next(e for e in manifest['entries'] if e['case_id']==cid and e['split']==split)
 raw=json.loads((ROOT/entry['path']/'oracle.json').read_text());oracle=CaseOracle.from_dict({k:x for k,x in raw.items() if k!='prefix_checks'},t)
 configs=v.freeze(Path(source),out/'configs');syntax=syntax_checker(configs,t,json.loads((ROOT/'labs/triangle3/images.lock.json').read_text()),Evidence(out/'syntax')).to_dict();reports=[syntax]
 scope=check_protocols(t,configs,ps['allowed_protocols'],fixed_asns=ps.get('bgp',{}).get('asns')) if syntax['status']=='pass' else None
 if scope is not None:reports.append(scope)
 try:
  if syntax['status']!='pass':result={'status':syntax['status'],'reports':reports,'errors':[dict(c,tool='syntax_checker') for c in syntax['errors']],'gate':'syntax'}
  elif scope['status']!='pass':result={'status':'fail','reports':reports,'errors':[dict(c,tool='protocol_scope') for c in scope['errors']],'gate':'protocol_scope'}
  else:
   v.lab.require_root()
   if t.topology_id=='sixrouter':
    session=v.lab.Session('benchmark-switch-to-six');v.lab.destroy(session);session.finish('pass','triangle3 stopped for sequential sixrouter')
    before=inventory('a1-sixrouter')
    command=[sys.executable,str(ROOT/'scripts/six_lab.py'),'reset','--configs',str(out/'configs')]
    Evidence(out/'lifecycle').run(command,timeout=600)
    after=inventory('a1-sixrouter')
    isolation=isolation_changes(before,after);unchanged=isolation['other_resources_unchanged'];fresh=len(after['own'])==len(t.nodes) and not set(before['own']).intersection(after['own'])
    dump(out/'reset-isolation.json',{'before':before,'after':after,**isolation,'fresh_container_ids':fresh})
    if not unchanged or not fresh:raise RuntimeError('Sixrouter reset isolation failed')
   else:
    Evidence(out/'lifecycle').run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],timeout=180)
    v.reset_candidate(configs,'ospf' in ps['allowed_protocols'],Evidence(out/'reset'))
   lab=lab_ping_tester(oracle,t,Evidence(out/'lab',lab_name='a1-'+t.topology_id),ospf='ospf' in ps['allowed_protocols'],ospf_spec=ps.get('ospf'),bgp_spec=ps.get('bgp'),prefix_checks=raw.get('prefix_checks',[])).to_dict()
   index=-1
   for c in lab['checks']:
    if c['property'].endswith('.reachability'):index+=1;c['property_id']=f'traffic:{index}:reachability'
    elif c['property'].endswith('.path'):c['property_id']=f'traffic:{index}:path'
   bf=verify(t,oracle,configs,out/'batfish',public_spec=ps,prefix_checks=raw.get('prefix_checks',[]))
   for report in (lab,bf):
    for c in report['checks']:
     if c['property'].startswith('prefix:'):c['property_id']=str(c['device'])+':'+c['property']
   reports.extend([lab,bf]);result=combine(reports)
 except Exception as exc:
  error={'device':None,'property':'evaluator_environment','expected':'clean calibrated lab/tools','observed':str(exc),'status':'environment_error','evidence':[str(p) for p in sorted((out/'lifecycle').glob('*command.json'))]+[str(out/'result.json')]}
  result={'status':'environment_error','reports':reports,'errors':[error]}
 result.update(case_id=cid,split=split,elapsed_seconds=time.monotonic()-started);dump(out/'result.json',result);return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',required=True);p.add_argument('--split',choices=['dev','evaluation'],default='dev');p.add_argument('--configs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=evaluate(a.case,a.split,a.configs,a.out);print(r['status']);return {'pass':0,'fail':1,'environment_error':2}[r['status']]
if __name__=='__main__':sys.exit(main())
