import json
from pathlib import Path
import unittest
from a1_intent_routing.policy_cut_feedback import payload
from a1_intent_routing.bgp_hybrid_eval import load_case


class PolicyCutTest(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[1]
        d=self.root/'runs/bgp02-grouped-feedback-20261124-01/dev_ebgp_prefix_02'
        if not (d/'policy-cut/summary.json').exists():self.skipTest('Local policy probe unavailable')
        read=lambda p:json.loads(p.read_text())
        self.plan=read(d/'ir.json');self.probe=read(d/'policy-cut/summary.json')
        self.result={'status':'environment_error','reports':[read(d/f) for f in ['syntax.json','scope.json','batfish.json']]}
        self.initial=read(self.root/'runs/dev-hybrid-20261124-02/initial/dev_ebgp_prefix_02.json')
        _,self.topology,_,_=load_case(self.root,'dev_ebgp_prefix_02')

    def test_all28_observations_retained_without_extra_network_decisions(self):
        p=payload(self.initial,'A2',self.plan,self.result,self.topology,self.probe)
        b=json.loads(p['messages'][-1]['content'])
        self.assertEqual(len(b['current_mapped_policy_measurement']['bindings']),14)
        self.assertEqual(sum(len(x['tested_prefix_actions']) for x in b['current_mapped_policy_measurement']['bindings']),28)
        self.assertEqual(p['options'],self.initial['options'])
        self.assertEqual(json.loads(p['messages'][-2]['content']),self.plan)

    def test_mismatched_binding_is_rejected(self):
        self.probe['rows'][0]['policy_id']='wrong'
        with self.assertRaises(ValueError):payload(self.initial,'A2',self.plan,self.result,self.topology,self.probe)
