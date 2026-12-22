"""Offline Batfish diagnosis of one saved candidate; no native deploy/model."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_ab_evidence_repair as study
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.batfish import verify
from a1_intent_routing.run_lock import acquire
OUT=study.OUT/'offline-batfish'
def main():
 study.check()
 with acquire(ROOT):
  if OUT.exists():raise RuntimeError('Preserve diagnosis;no retry')
  OUT.mkdir();result={'scope':'Batfish verification/policy probes only;native lab not run','status':'environment_error','model_calls':0,'native_deploys':0}
  try:
   public,t,base,d=load_case(ROOT,'dev_ebgp_prefix_02');raw=study.r.read(d/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},t)
   files={n:study.OUT/'configs'/(n+'.conf') for n in base}
   bf=verify(t,oracle,files,OUT/'verification',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
   study.r.save(OUT/'batfish-report.json',bf);result['batfish_status']=bf['status']
   from pybatfish.client.session import Session
   from pybatfish.datamodel.route import BgpRoute
   session=Session(host='127.0.0.1',timeout=15);session.set_network('a1-intent-routing');session.set_snapshot(bf['snapshot_name'])
   bindings=json.loads(session.q.bgpPeerConfiguration().answer().frame().to_json(orient='records',default_handler=str));study.r.save(OUT/'peer-bindings.json',bindings)
   ir=study.r.read(study.OUT/'candidate-ir.json');rows=[]
   for node in ir['devices']:
    for peer in node['peers']:
     if not peer['ipv4']:continue
     matches=[b for b in bindings if b['Node'].lower()==node['id'].lower() and str(b['Remote_IP'])==peer['address']]
     if len(matches)!=1:raise RuntimeError('Peer binding ambiguity')
     bound=matches[0];policies=bound['Export_Policy']
     if not isinstance(policies,list) or len(policies)!=1:raise RuntimeError('Uncalibrated export policy mapping')
     local=str(bound.get('Local_IP') or '')
     if not local:
      # Derive only transport source address from public link endpoints.
      local=next(str(t.interfaces[a].ip) for link in t.links for a,b in ((link.a,link.b),(link.b,link.a)) if a.node==node['id'] and str(t.interfaces[b].ip)==peer['address'])
     route=BgpRoute(network='192.168.2.0/24',originatorIp=local,originType='igp',protocol='bgp',sourceProtocol='connected',nextHopIp=local,localPreference=100)
     data=json.loads(session.q.testRoutePolicies(nodes=node['id'].lower(),policies=policies[0],direction='out',inputRoutes=[route]).answer().frame().to_json(orient='records',default_handler=str))
     recognized=len(data)==1 and data[0].get('Node','').lower()==node['id'].lower() and data[0].get('Policy_Name')==policies[0] and data[0].get('Action') in ('PERMIT','DENY')
     rows.append({'node':node['id'],'peer':peer['id'],'address':peer['address'],'prefix':'192.168.2.0/24','direction':'out','binding':bound,'expected':'DENY','observed':data[0].get('Action') if recognized else None,'status':'pass' if recognized and data[0]['Action']=='DENY' else 'fail' if recognized else 'environment_error','raw_rows':data})
   study.r.save(OUT/'export-policy-probes.json',rows);result.update(status='completed',policy_probe_pass=sum(x['status']=='pass' for x in rows),policy_probe_fail=sum(x['status']=='fail' for x in rows),policy_probe_unknown=sum(x['status']=='environment_error' for x in rows))
  except Exception as exc:result['error']=str(exc)
  finally:study.r.save(OUT/'summary.json',result)
  print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
