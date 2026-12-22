from pathlib import Path
import json
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
from a1_intent_routing.grouped_export_feedback import payload
from a1_intent_routing.bgp_hybrid_eval import load_case


class GroupedTest(unittest.TestCase):
    def setUp(self):
        import replay_projection_diagnostics as native
        if not (native.OUT/'state.json').exists():self.skipTest('Local native artifacts unavailable')
        read=lambda p:json.loads(p.read_text())
        s=read(native.OUT/'state.json');self.result=read(Path(s['completed']['dev_ebgp_prefix_02--v3']['result']))
        self.plan=read(ROOT/'runs/compact-feedback-v3-dev-20261124-01/dev_ebgp_prefix_02/ir.json')
        self.initial=read(ROOT/'runs/dev-hybrid-20261124-02/initial/dev_ebgp_prefix_02.json')
        _,self.topology,_,_=load_case(ROOT,'dev_ebgp_prefix_02')

    def test_all_failed_peers_kept_without_filling_decisions(self):
        p=payload(self.initial,'A2',self.plan,self.result,self.topology)
        body=json.loads(p['messages'][-1]['content'])
        report=next(r for r in self.result['reports'] if r['tool']=='bgp_export_tester')
        expected=[c for c in report['checks'] if c['status']=='fail' and c['property'].startswith('export_policy:')]
        actual=[x for r in body['root_findings'] for x in r['all_failed_bound_peers']]
        self.assertEqual(len(actual),len(expected));self.assertGreater(len(actual),3)
        for row in actual:
            node=next(d for d in self.plan['devices'] if d['id']==row['device_id'])
            peer=next(x for x in node['peers'] if x['id']==row['peer_id'])
            self.assertEqual(peer['export'],row['policy_id'])
        self.assertEqual(p['options'],self.initial['options'])

    def test_a1_feedback_still_literal(self):
        p=payload(self.initial,'A1',self.plan,self.result,self.topology)
        self.assertEqual(p['messages'][-1]['content'],'FAIL')
