"""Validate draft 32-case inputs/oracles and path consistency without claiming verification."""
import json,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.contracts import Topology,NetworkCheck
manifest=json.loads((ROOT/'data/benchmark/manifest.json').read_text());counts=Counter();ids=set();errors=[];fingerprints=set()
for e in manifest['entries']:
 try:
  d=ROOT/e['path'];public=json.loads((d/'public.json').read_text());oracle=json.loads((d/'oracle.json').read_text());spec=public['specification']
  t=Topology.from_dict(json.loads((d/public['topology']).read_text()))
  assert e['case_id']==public['case_id']==oracle['case_id']==spec['case_id']
  assert e['case_id'] not in ids;ids.add(e['case_id'])
  for i,c in enumerate(spec['traffic']):NetworkCheck.parse(c,f'public.traffic[{i}]',t)
  for key in ('checks','regression_checks'):
   for i,c in enumerate(oracle[key]):NetworkCheck.parse(c,f'oracle.{key}[{i}]',t)
  # Operator traffic and oracle traffic must be equivalent, including regression inventory.
  canonical=lambda rows:sorted(json.dumps(x,sort_keys=True) for x in rows)
  assert canonical(spec['traffic'])==canonical(oracle['checks']+oracle['regression_checks'])
  required={}
  for c in spec['traffic']:
   path=c['required_path']
   for src,dst in zip(path[1:-2],path[2:-1]):
    key=(src,c['destination']['node']);old=required.setdefault(key,dst)
    assert old==dst, f'conflicting forwarding requirements: {key} {old}/{dst}'
  fingerprint=(e['task_group'],json.dumps({k:v for k,v in spec.items() if k not in ('case_id','source','schema_version')},sort_keys=True))
  assert fingerprint not in fingerprints, 'duplicate public scenario across splits'
  fingerprints.add(fingerprint)
  counts[(e['split'],e['task_group'])]+=1
 except Exception as exc:errors.append({'case_id':e['case_id'],'error':str(exc)})
for group in ('static','ospf','ebgp_prefix','path_regression'):
 for split,number in (('dev',2),('evaluation',6)):
  if counts[split,group]!=number:errors.append({'group':group,'split':split,'expected':number,'actual':counts[split,group]})
print(json.dumps({'validated_cases':len(ids),'counts':{str(k):v for k,v in counts.items()},'errors':errors,'scope':'offline contracts/equivalence only; references UNVERIFIED'},ensure_ascii=False,indent=2));sys.exit(bool(errors))
