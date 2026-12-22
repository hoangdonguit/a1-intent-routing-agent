import unittest,json
from pathlib import Path
from types import SimpleNamespace
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_offline_policy_probes import check
ROOT=Path(__file__).resolve().parents[1]
class Frame:
 def __init__(self,rows):self.rows=rows
 def answer(self):return self
 def frame(self):return self
 def to_json(self,**kw):return json.dumps(self.rows)
class ProbeTest(unittest.TestCase):
 def data(self):
  public,t,_,_=load_case(ROOT,'dev_ebgp_prefix_02');p=json.loads((ROOT/'tests/fixtures/bgp-obligations-parent.json').read_text())
  for n in p['devices']:n['originate']=['192.168.2.0/24'] if n['id']=='R4' else []
  bindings=[{'Node':n['id'],'Remote_IP':peer['address'],'Export_Policy':['actual-out-'+n['id']+'-'+peer['id']]} for n in p['devices'] for peer in n['peers']]
  return public,t,p,bindings
 def test_nonorigin_permit_is_diagnostic_not_new_deny_assertion(self):
  public,t,p,bindings=self.data()
  def probe(**kw):
   self.assertEqual(kw['direction'],'out');self.assertTrue(kw['policies'].startswith('actual-out-'))
   return Frame([{'Node':kw['nodes'],'Policy_Name':kw['policies'],'Action':'PERMIT'}])
  session=SimpleNamespace(q=SimpleNamespace(bgpPeerConfiguration=lambda:Frame(bindings),testRoutePolicies=probe))
  result=check(session,p,t,public)
  self.assertEqual(sum(x['status']=='fail' for x in result['checks']),2)
  self.assertEqual(sum(x['status']=='pass' for x in result['checks']),12)
 def test_missing_mapping_rejected(self):
  public,t,p,_=self.data();session=SimpleNamespace(q=SimpleNamespace(bgpPeerConfiguration=lambda:Frame([])))
  with self.assertRaises(ValueError):check(session,p,t,public)
 def test_wrong_returned_policy_is_not_positive_evidence(self):
  public,t,p,bindings=self.data()
  session=SimpleNamespace(q=SimpleNamespace(bgpPeerConfiguration=lambda:Frame(bindings),testRoutePolicies=lambda **kw:Frame([{'Node':kw['nodes'],'Policy_Name':'WRONG','Action':'DENY'}])))
  result=check(session,p,t,public)
  self.assertEqual(result['status'],'environment_error');self.assertTrue(all(x['status']=='environment_error' for x in result['checks']))
