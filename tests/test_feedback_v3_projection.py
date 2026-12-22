import json
from pathlib import Path
import unittest
from a1_intent_routing.compact_feedback_v3 import payload
from a1_intent_routing.frr_interface_predeclare import project


class ProjectionTest(unittest.TestCase):
    def test_predeclares_only_later_candidate_interface_and_preserves_source(self):
        original='hostname R1\nrouter ospf\n passive-interface eth3\nexit\ninterface eth3\n ip address 192.168.1.1/24\nexit\n'
        output,report=project(original)
        self.assertEqual(output,'interface eth3\nexit\n'+original)
        self.assertEqual(report['predeclared'],['eth3'])
        self.assertFalse(report['addresses_added'])

    def test_undefined_interface_is_not_inferred(self):
        text='router ospf\n passive-interface eth9\nexit\n'
        self.assertEqual(project(text)[0],text)

    def test_existing_early_declaration_and_bgp_are_unchanged(self):
        for text in ['interface eth3\nexit\nrouter ospf\n passive-interface eth3\nexit\n',
                     'router bgp 65001\n neighbor 10.0.0.1 remote-as 65002\nexit\n']:
            self.assertEqual(project(text)[0],text)


class FeedbackTest(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[1]
        self.out=self.root/'runs/dev-hybrid-20261124-02'
        if not (self.out/'state.json').exists():self.skipTest('Local artifacts unavailable')

    def request(self,cid,method='A2'):
        source=self.out/'trials'/(cid+'--A2--0')/'round-0'
        from a1_intent_routing.bgp_hybrid_eval import load_case
        _,topology,_,_=load_case(self.root,cid)
        read=lambda p:json.loads(p.read_text())
        initial=read(self.out/'initial'/(cid+'.json'))
        return initial,payload(initial,method,read(source/'ir.json'),read(source/'result.json'),topology)

    def test_coverage_rows_are_explicitly_existing_not_missing(self):
        initial,request=self.request('dev_ebgp_prefix_01')
        body=json.loads(request['messages'][-1]['content'])
        self.assertNotIn('gaps',body['coverage'])
        self.assertTrue(all(r['currently_configured'] and r['not_a_missing_prefix'] for r in body['coverage']['existing_unsupported_origin_statements']))
        self.assertEqual(request['options'],initial['options'])

    def test_sender_policy_location_is_bound_to_actual_peer(self):
        _,request=self.request('dev_ebgp_prefix_02');body=json.loads(request['messages'][-1]['content'])
        self.assertTrue(body['root_findings'])
        for row in body['root_findings']:
            self.assertEqual(row['tool'],'bgp_export_tester')
            self.assertEqual(row['location']['direction'],'export')
            self.assertTrue(row['location']['peer_id'])

    def test_a1_still_only_fail(self):
        _,request=self.request('dev_ebgp_prefix_02','A1')
        self.assertEqual(request['messages'][-1]['content'],'FAIL')
