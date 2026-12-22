import unittest,json
from copy import deepcopy
from pathlib import Path
from a1_intent_routing import bgp_obligations as ledger,bgp_object_transaction as atomic
from a1_intent_routing.bgp_hybrid_eval import load_case
ROOT=Path(__file__).resolve().parents[1]
class ObligationTest(unittest.TestCase):
 def setUp(self):
  self.public,self.topology,self.base,_=load_case(ROOT,'dev_ebgp_prefix_02')
  self.parent=json.loads((ROOT/'tests/fixtures/bgp-obligations-parent.json').read_text())
 def inspect(self,p):return ledger.check(p,self.public,self.topology,self.base)
 def control(self):
  p=deepcopy(self.parent)
  p['policies']=[{'id':'transit','rules':[],'default':'permit'},{'id':'stopH2','rules':[{'id':'h2','prefix':'192.168.2.0/24','action':'deny'}],'default':'permit'}]
  for n in p['devices']:
   n['originate']={'R1':['192.168.1.0/24'],'R4':['192.168.2.0/24'],'R6':['192.168.3.0/24']}.get(n['id'],[])
   for peer in n['peers']:peer.update({'import':'transit','export':'stopH2'})
  return p
 def test_real_last_patch_replay_detects_three_unresolved_families(self):
  patch=json.loads((ROOT/'tests/fixtures/bgp-obligations-last-patch.json').read_text());p=deepcopy(self.parent)
  after=atomic.apply(p,patch);report=self.inspect(after)
  self.assertEqual(p,self.parent);self.assertFalse(report['offline_ready'])
  self.assertEqual(report['counts']['IN']['open'],1);self.assertEqual(report['counts']['OUT']['open'],14);self.assertEqual(report['counts']['ORIGINATION']['coverage_blocked'],15)
  diff=ledger.compare(self.inspect(p),report,patch,p,after)
  self.assertEqual(len(diff['unhelpful_unchanged_actions']),6)
 def test_in_label_is_R1_receiving_from_R6(self):
  report=self.inspect(self.parent);row=next(r for r in report['rows'] if r['id']=='IN:R1:10.6.6.1:in')
  self.assertEqual(row['router_applying'],'R1');self.assertEqual(row['peer_router'],'R6');self.assertEqual(row['route_direction'],'R6 -> R1')
 def test_checker_control_ready_not_full_pass(self):
  report=self.inspect(self.control());self.assertTrue(report['offline_ready']);self.assertNotIn('full_pass',report)
 def test_broad_export_deny_cannot_fake_joint_success(self):
  p=self.control();p['policies'][1].update(rules=[],default='deny');report=self.inspect(p)
  self.assertFalse(report['offline_ready']);self.assertTrue(any(r['id'].startswith('KEEP_TRANSFER:') and r['state']=='open' for r in report['rows']))
 def test_unchanged_action_not_flagged_without_open_obligation(self):
  p=self.control();report=self.inspect(p);patch={'actions':[{'op':'set_originate','device_id':'R1','prefixes':['192.168.1.0/24']}]}
  self.assertEqual(ledger.compare(report,report,patch,p,p)['unhelpful_unchanged_actions'],[])
 def test_policy_scope_follows_current_grader_not_all_nonorigins(self):
  p=self.control();p['policies'][1]['rules']=[];report=self.inspect(p)
  failed=[r for r in report['rows'] if r['family']=='OUT' and r['state']=='open']
  self.assertEqual(len(failed),2);self.assertEqual({r['router_applying'] for r in failed},{'R4'})
  self.assertEqual(len([r for r in report['rows'] if r['family']=='OUT']),14)
 def test_missing_source_and_transit_origin_remain_blocked(self):
  p=self.control()
  for n in p['devices']:
   if n['id']=='R4':n['originate']=[]
   if n['id']=='R2':n['originate']=['192.168.2.0/24']
  report=self.inspect(p)
  self.assertTrue(any(r['id']=='KEEP_SOURCE:R4:192.168.2.0/24' and r['state']=='open' for r in report['rows']))
  self.assertTrue(any(r['id']=='ORIGIN:R2:192.168.2.0/24' and r['state']=='coverage_blocked' for r in report['rows']))
