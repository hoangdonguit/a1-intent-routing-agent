import unittest
from a1_intent_routing.bgp_prefix_sources import lower,VERSION
from a1_intent_routing.bgp_plan import PlanError
class PrefixSourcesTest(unittest.TestCase):
 def test_literal_wrong_source_preserved_and_draft_policies_kept(self):
  draft={'policies':{'p':'own model decisions'},'bindings':{'peer':'own model binding'},'originate':{'R4':['192.168.2.0/24']}}
  d={'version':VERSION,'sources_by_prefix':{'192.168.2.0/24':['R2']}}
  out=lower(d,draft,['192.168.2.0/24'],['R2','R4'])
  self.assertEqual(out['originate'],{'R2':['192.168.2.0/24'],'R4':[]})
  self.assertEqual(out['policies'],draft['policies']);self.assertEqual(draft['originate']['R4'],['192.168.2.0/24'])
 def test_missing_prefix_or_unknown_router_not_filled(self):
  with self.assertRaises(PlanError):lower({'version':VERSION,'sources_by_prefix':{}},{},['192.168.2.0/24'],['R4'])
  with self.assertRaises(PlanError):lower({'version':VERSION,'sources_by_prefix':{'192.168.2.0/24':['R9']}},{},['192.168.2.0/24'],['R4'])
