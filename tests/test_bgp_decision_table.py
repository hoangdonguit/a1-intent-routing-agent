import unittest,json
from pathlib import Path
from copy import deepcopy
from a1_intent_routing import bgp_decision_table as table,bgp_object_transaction as atomic
from a1_intent_routing.bgp_plan import PlanError
ROOT=Path(__file__).resolve().parents[1]
class DecisionTableTest(unittest.TestCase):
 def setUp(self):self.parent=json.loads((ROOT/'tests/fixtures/bgp-obligations-parent.json').read_text())
 def decision(self):return {'version':table.VERSION,'policies':{'p1':{'rules':[],'default':'permit'},'p2':{'rules':[],'default':'deny'}},'originate':{n['id']:list(n['originate']) for n in self.parent['devices']},'bindings':{k:{'import':'p1','export':'p2'} for k in table.peer_keys(self.parent)}}
 def test_missing_peer_or_router_is_rejected_not_filled(self):
  d=self.decision();d['bindings'].pop('R1__R6')
  with self.assertRaises(PlanError):table.lower(self.parent,d)
  d=self.decision();d['originate'].pop('R2')
  with self.assertRaises(PlanError):table.lower(self.parent,d)
 def test_every_value_literal_and_parent_identity_preserved(self):
  old=deepcopy(self.parent);d=self.decision();d['originate']['R2']=['203.0.113.0/24'];patch=table.lower(self.parent,d)
  self.assertEqual(len(patch['actions']),20);self.assertEqual(self.parent,old)
  candidate=atomic.apply(self.parent,patch)
  self.assertEqual(next(n for n in candidate['devices'] if n['id']=='R2')['originate'],['203.0.113.0/24'])
  for a in patch['actions']:
   if a['op']=='put_peer':
    original=next(p for n in self.parent['devices'] if n['id']==a['device_id'] for p in n['peers'] if p['id']==a['peer']['id'])
    for k in ('id','address','remote_as','ipv4'):self.assertEqual(a['peer'][k],original[k])
    self.assertEqual(a['peer']['export_policy']['default'],'deny')
 def test_invalid_policy_reference_and_prefix_not_rescued(self):
  d=self.decision();d['bindings']['R1__R6']['import']='missing'
  with self.assertRaises(PlanError):table.lower(self.parent,d)
  d=self.decision();d['policies']['p2']['rules']=[{'prefix':'999.0.0.0/24','action':'deny'}]
  with self.assertRaises(PlanError):table.lower(self.parent,d)
 def test_wrong_complete_decisions_are_not_auto_rescued_by_ledger(self):
  from a1_intent_routing.bgp_hybrid_eval import load_case
  from a1_intent_routing.bgp_obligations import check
  public,topology,base,_=load_case(ROOT,'dev_ebgp_prefix_02');d=self.decision()
  for n in d['originate']:d['originate'][n]={'R1':['192.168.1.0/24'],'R4':['192.168.2.0/24'],'R6':['192.168.3.0/24']}.get(n,[])
  # Complete but overly broad OUT deny remains wrong.
  candidate=atomic.apply(self.parent,table.lower(self.parent,d));self.assertFalse(check(candidate,public,topology,base)['offline_ready'])
  # Control values are verifier fixtures, never sent to generation.
  d['policies']['p2']={'rules':[{'prefix':'192.168.2.0/24','action':'deny'}],'default':'permit'}
  candidate=atomic.apply(self.parent,table.lower(self.parent,d));self.assertTrue(check(candidate,public,topology,base)['offline_ready'])
