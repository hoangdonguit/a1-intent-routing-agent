import unittest
from copy import deepcopy
from a1_intent_routing.bgp_root_feedback import build
class RootFeedbackTest(unittest.TestCase):
 def test_independent_families_not_lost_to_export_volume(self):
  parent={'devices':[{'id':'R1','peers':[{'id':'p','address':'10.0.0.2','import':'none','export':'P'}]}]}
  report={'status':'environment_error','reports':[{'tool':'bgp_export_tester','checks':[{'status':'fail','property':f'export_policy:10.0.0.{i}:192.168.2.0/24','expected':'DENY','observed':'PERMIT'} for i in range(14)]},{'tool':'lab_ping_tester','checks':[{'status':'fail','property':'intent.reachability','property_id':'traffic:0:reachability','expected':True,'observed':False},{'status':'fail','property':'convergence','observed':{'neighbors':{'R1':{'peers':{'10.0.0.2':{'state':'Established','peerState':'Policy'}}}}}}]},{'tool':'batfish_verifier','checks':[{'status':'environment_error','property':'bgp_origination_coverage','observed':[{'device':'R1','prefix':'192.168.2.0/24','reason':'coverage'}]}]}]}
  before=deepcopy(report);result=build(report,parent)
  self.assertEqual(report,before);self.assertEqual(len(result['export_policy_failures']),14)
  self.assertEqual(len(result['native_traffic_failures']),1);self.assertEqual(len(result['coverage_limits']),1)
  self.assertEqual(result['native_policy_state'][0]['configured_import'],'none')
 def test_no_unobserved_policy_state_inferred(self):
  result=build({'status':'fail','reports':[]},{'devices':[]})
  self.assertEqual(result['native_policy_state'],[]);self.assertEqual(result['export_policy_failures'],[])
