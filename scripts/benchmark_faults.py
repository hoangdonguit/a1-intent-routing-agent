"""Targeted negative controls over independent references. Never invokes an LLM."""
import argparse,json,shutil,sys
from pathlib import Path
from benchmark_evaluator import ROOT,evaluate,dump,v
from a1_intent_routing.contracts import Topology,CaseOracle
from a1_intent_routing.verifiers import syntax_checker,Evidence
from a1_intent_routing.batfish import verify
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire

def mutate(directory,public,target):
 shutil.copytree(directory/'reference',target);ps=public['specification'];group=public['task_group']
 if group in ('static','path_regression'):
  index=ps.get('regression_indices',[0])[0] if group=='path_regression' else 0
  c=ps['traffic'][index];node=c['required_path'][1];prefix='192.168.'+c['destination']['node'][1:]+'.0/24';p=target/f'{node}.conf'
  old=p.read_text();lines=[l for l in old.splitlines() if not l.startswith('ip route '+prefix+' ')];assert len(lines)<len(old.splitlines());p.write_text('\n'.join(lines)+'\n')
  return {'property':f'traffic:{index}:reachability','device':None,'fault':'remove required static route'}
 if group=='ospf':
  path=ps['traffic'][0]['required_path'];node=path[1];peer=path[2]
  topology=json.loads((directory/public['topology']).read_text());iface=next(a['interface'] for link in topology['links'] for a,b in ((link['a'],link['b']),(link['b'],link['a'])) if a['node']==node and b['node']==peer)
  p=target/f'{node}.conf';old=p.read_text()
  if 'uniform_link_cost' in ps['ospf']:
   cost=ps['ospf']['uniform_link_cost'];a=f'interface {iface}\n ip ospf cost {cost}';assert a in old;p.write_text(old.replace(a,f'interface {iface}\n ip ospf cost {cost+7}',1))
   return {'property':'ospf_interface:'+iface,'device':node,'fault':'violate explicit operator fixed OSPF cost'}
  p.write_text(old+f'\nrouter ospf\n passive-interface {iface}\nexit\n')
  return {'property':'ospf_interface:'+iface,'device':node,'fault':'make required router adjacency interface passive'}
 denied=ps['bgp']['deny_export_hosts']
 if denied:
  h=denied[0];prefix='192.168.'+h[1:]+'.0/24'
  for p in target.glob('*.conf'):
   p.write_text('\n'.join(l for l in p.read_text().splitlines() if not ('ip prefix-list EXPORT' in l and ' deny '+prefix in l))+'\n')
  return {'property':'prefix:'+prefix,'device':None,'fault':'remove denied-prefix export filter'}
 h='H2';prefix='192.168.2.0/24';p=target/'R4.conf';old=p.read_text();a='  network '+prefix;assert a in old;p.write_text(old.replace(a,''));return {'property':'prefix:'+prefix,'device':None,'fault':'missing required BGP LAN announcement'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--split',choices=['dev','evaluation'],default='dev');p.add_argument('--out',type=Path,required=True);p.add_argument('--lab',action='store_true');a=p.parse_args();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False);rows=[]
 if a.lab:lock=acquire(ROOT);v.lab.require_root()
 try:
  for e in json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries']:
   if e['split']!=a.split:continue
   d=ROOT/e['path'];public=json.loads((d/'public.json').read_text());out=a.out/e['case_id'];out.mkdir();target=mutate(d,public,out/'candidate')
   if a.lab:result=evaluate(e['case_id'],a.split,out/'candidate',out/'evaluation')
   else:
    t=Topology.from_dict(json.loads((d/public['topology']).read_text()));raw=json.loads((d/'oracle.json').read_text());oracle=CaseOracle.from_dict({k:x for k,x in raw.items() if k!='prefix_checks'},t);configs={n.name:out/'candidate'/f'{n.name}.conf' for n in t.nodes if n.kind=='router'}
    syntax=syntax_checker(configs,t,json.loads((ROOT/'labs/triangle3/images.lock.json').read_text()),Evidence(out/'syntax')).to_dict();reports=[syntax]
    if syntax['status']=='pass':reports.append(verify(t,oracle,configs,out/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[])))
    result={'reports':reports,'status':'environment_error' if any(r['status']=='environment_error' for r in reports) else 'fail' if any(r['status']=='fail' for r in reports) else 'pass'}
   dump(out/'result.json',result)
   found=[c for r in result['reports'] for c in r['checks'] if c['property']==target['property'] and (target['device'] is None or c['device']==target['device']) and c['status']=='fail']
   assertion=result['status']=='fail' and bool(found)
   rows.append({'case_id':e['case_id'],'target':target,'observed':result['status'],'assertion_pass':assertion,'result':str(out/'result.json')});print(e['case_id'],result['status'],'target_detected',bool(found),flush=True)
 finally:
  if a.lab:
   import subprocess
   subprocess.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],check=True,timeout=180)
   session=v.lab.Session('faults-final-restore');v.lab.destroy(session);v.lab.deploy(session);session.finish('pass','restored triangle3 static base')
  dump(a.out/'summary.json',{'entries':rows,'all_assertions_pass':bool(rows) and all(r['assertion_pass'] for r in rows),'coverage':['syntax','batfish']+(['lab'] if a.lab else []),'split':a.split,'scope':'one targeted fault per case; not every possible error'})
 return int(not all(r['assertion_pass'] for r in rows))
if __name__=='__main__':sys.exit(main())
