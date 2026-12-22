import unittest
from pathlib import Path
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_public_prefix_requirements import build
ROOT=Path(__file__).resolve().parents[1]
class PublicPrefixViewTest(unittest.TestCase):
 def test_H2_availability_and_export_are_distinct(self):
  public,t,_,_=load_case(ROOT,'dev_ebgp_prefix_02');view=build(public,t);h2=next(r for r in view['prefix_requirements'] if r['host']=='H2')
  self.assertTrue(h2['local_source_availability_required']);self.assertTrue(h2['must_not_be_advertised_over_any_eBGP_session']);self.assertFalse(h2['remote_BGP_learning_required'])
  self.assertEqual(h2['prefix'],'192.168.2.0/24')
  self.assertNotIn('originate',view);self.assertNotIn('policies',view)
 def test_not_hardcoded_H2_ban(self):
  public,t,_,_=load_case(ROOT,'dev_ebgp_prefix_01');view=build(public,t)
  self.assertTrue(all(not r['must_not_be_advertised_over_any_eBGP_session'] for r in view['prefix_requirements']))
 def test_public_topology_coverage_is_fact_not_relocated_answer(self):
  public,t,_,_=load_case(ROOT,'dev_ebgp_prefix_02');view=build(public,t)
  r2=next(r for r in view['coverage_facts'] if r['router']=='R2')
  self.assertNotIn('192.168.2.0/24',r2['exact_connected_prefixes'])
  self.assertEqual(next(r['physically_attached_router'] for r in view['public_attachment_facts'] if r['host']=='H2'),'R4')
