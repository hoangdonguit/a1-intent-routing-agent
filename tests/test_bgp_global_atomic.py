import unittest
from copy import deepcopy
from a1_intent_routing import bgp_global_atomic as g
from a1_intent_routing.bgp_plan import PlanError
class GlobalAtomicTest(unittest.TestCase):
 def parent(self):return {'version':'bgp-plan-v1','policies':[{'id':'p','rules':[],'default':'permit'}],'devices':[{'id':'R1','asn':65001,'originate':[],'peers':[{'id':'x','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'none','export':'p'}]}]}
 def test_shared_policy_literal_and_parent_immutable(self):
  p=self.parent();old=deepcopy(p);out=g.apply(p,{'version':g.VERSION,'actions':[{'op':'put_policy','policy':{'id':'p','rules':[],'default':'deny'}}]})
  self.assertEqual(p,old);self.assertEqual(out['policies'][0]['default'],'deny');self.assertEqual(out['devices'],p['devices'])
 def test_duplicate_origination_rejected(self):
  a={'op':'set_originate','device_id':'R1','prefixes':[]}
  with self.assertRaises(PlanError):g.apply(self.parent(),{'version':g.VERSION,'actions':[a,a]})
 def test_parent_child_rejected(self):
  peer=self.parent()['devices'][0]['peers'][0]
  with self.assertRaises(PlanError):g.apply(self.parent(),{'version':g.VERSION,'actions':[{'op':'put_peer','device_id':'R1','peer':peer},{'op':'set_binding','device_id':'R1','peer_id':'x','direction':'export','policy_id':'p'}]})
 def test_bad_asn_not_rescued(self):
  p=g.apply(self.parent(),{'version':g.VERSION,'actions':[{'op':'set_asn','device_id':'R1','asn':64599}]})
  self.assertEqual(p['devices'][0]['asn'],64599)
