from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from a1_intent_routing.bgp_mixed_eligibility import eligibility, terminal, repair_payload


class MixedEligibilityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.evidence = Path(self.tmp.name) / 'observation.json'
        self.evidence.write_text('{}')
        error = {'status': 'fail', 'device': 'R2', 'property': 'bgp_peer.10.0.0.2',
                 'expected': 'Established', 'observed': 'Active', 'evidence': [str(self.evidence)]}
        reports = [{'tool': name, 'status': 'pass', 'checks': [], 'errors': [], 'unsupported': []}
                   for name in ('syntax_checker', 'protocol_scope', 'lab_ping_tester', 'batfish_verifier', 'bgp_export_tester')]
        reports[2].update(status='fail', checks=[deepcopy(error)], errors=[error])
        reports[3].update(status='environment_error', unsupported=['Transit/nonconnected network origination: known'],
                          errors=[{'status': 'environment_error', 'property': 'bgp_origination_coverage',
                                   'observed': [{'device': 'R2'}], 'evidence': [str(self.evidence)]}])
        self.result = {'status': 'environment_error', 'reports': reports, 'errors': [], 'disagreements': []}

    def test_mixed_can_continue_but_original_verdict_and_b1_do_not_change(self):
        before = deepcopy(self.result)
        self.assertTrue(eligibility(self.result)['eligible'])
        self.assertIsNone(terminal('A2', 0, self.result, 'new', []))
        self.assertIsNone(terminal('A1', 0, self.result, 'new', []))
        self.assertEqual(terminal('B1', 0, self.result, 'new', []), 'tool_environment')
        self.assertEqual(terminal('A2', 1, self.result, 'old', ['old']), 'stagnated')
        self.assertEqual(terminal('A2', 5, self.result, 'new', []), 'budget_exhausted')
        self.assertEqual(self.result, before)

    def test_coverage_only_and_unproven_failures_stop(self):
        for edit in ('no_fail', 'no_check', 'missing_file'):
            r = deepcopy(self.result)
            if edit == 'no_fail':
                r['reports'][2].update(status='pass', checks=[], errors=[])
            elif edit == 'no_check':
                r['reports'][2]['checks'] = []
            else:
                r['reports'][2]['checks'][0]['evidence'] = ['/no/such/evidence']
            self.assertFalse(eligibility(r)['eligible'])
            self.assertEqual(terminal('A2', 0, r, 'new', []), 'tool_environment')

    def test_outage_parser_extra_coverage_disagreement_and_missing_tool_stop(self):
        for kind in ('parser', 'outage', 'other_coverage', 'disagreement', 'missing_tool', 'duplicate'):
            r = deepcopy(self.result)
            if kind == 'parser':
                r['reports'][3]['errors'][0]['property'] = 'parser_failure'
            elif kind == 'outage':
                r['reports'][2]['status'] = 'environment_error'
            elif kind == 'other_coverage':
                r['reports'][3]['unsupported'].append('other')
            elif kind == 'disagreement':
                r['disagreements'] = [{'property': 'prefix'}]
            elif kind == 'missing_tool':
                r['reports'].pop()
            else:
                r['reports'].append(deepcopy(r['reports'][0]))
            self.assertFalse(eligibility(r)['eligible'], kind)

    def test_fixed_schema_a1_literal_a2_only_evidenced_native_errors(self):
        initial = {'messages': [{'role': 'user', 'content': 'PUBLIC'}], 'format': {}, 'options': {'seed': 539}}
        history = [{'content': 'raw', 'plan': None, 'evaluation': self.result}]
        a1 = repair_payload(initial, history, 'A1', {'R1', 'R2'})
        a2 = repair_payload(initial, history, 'A2', {'R1', 'R2'})
        self.assertEqual(a1['format'], a2['format'])
        self.assertEqual(a1['messages'][-2]['content'], 'FAIL')
        self.assertIn('bgp_peer.10.0.0.2', a2['messages'][-2]['content'])
        self.assertNotIn('bgp_origination_coverage', a2['messages'][-2]['content'])
        changed = deepcopy(history)
        changed[0]['evaluation']['reports'][2]['errors'][0]['observed'] = 'PRIVATE OTHER ERROR'
        self.assertEqual(a1, repair_payload(initial, changed, 'A1', {'R1', 'R2'}))


if __name__ == '__main__':
    unittest.main()
