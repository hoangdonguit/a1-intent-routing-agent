import unittest
from a1_intent_routing.bgp_host_source_choice import lower,VERSION
from a1_intent_routing.bgp_plan import PlanError
class HostChoiceTest(unittest.TestCase):
 def test_wrong_choice_not_relocated(self):
  d={'policies':{'p':'model'},'bindings':{'x':'model'}}
  out=lower({'version':VERSION,'source_router_for_host_lan':{'H2':'R2'}},d,{'H2':'192.168.2.0/24'},['R2','R4'])
  self.assertEqual(out['originate'],{'R2':['192.168.2.0/24'],'R4':[]});self.assertEqual(out['policies'],d['policies'])
 def test_missing_choice_not_defaulted(self):
  with self.assertRaises(PlanError):lower({'version':VERSION,'source_router_for_host_lan':{}},{},{'H2':'192.168.2.0/24'},['R4'])
