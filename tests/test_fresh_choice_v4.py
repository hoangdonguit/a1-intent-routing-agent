"""Fresh-choice v4: static back to v1, A2 next-hop findings. Offline; no model, no lab."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v4 as prep4
import run_fresh_choice_dev_v4 as run4
from a1_intent_routing.benchmark import load_public

V3 = ROOT / 'runs/fresh-choice-dev-v3-20261209-02'
V1 = ROOT / 'runs/fresh-choice-dev-20261207-01'


class PrepTest(unittest.TestCase):
    def test_only_static_differs_between_arms_and_only_in_system_prompt(self):
        for e in p2.dev_entries():
            a, b = (prep4.request(e['case_id'], e['task_group'], arm) for arm in ('control', 'treatment'))
            self.assertTrue(p2.only_system_prompt_differs(a, b), e['case_id'])
            self.assertEqual(a != b, e['task_group'] == 'static', e['case_id'])

    def test_static_treatment_is_the_closed_v1_payload(self):
        if not V1.exists():
            self.skipTest('closed v1 campaign not present')
        saved = json.loads((V1 / 'trials/dev_static_02--B1--0/round-0/payload.json').read_text())
        self.assertEqual(prep4.request('dev_static_02', 'static', 'treatment')['messages'], saved['messages'])

    def test_path_payload_equals_v3_run(self):
        if not V3.exists():
            self.skipTest('v3 run not present')
        saved = json.loads((V3 / 'trials/dev_path_regression_01--B1--0/round-0/payload.json').read_text())
        self.assertEqual(prep4.request('dev_path_regression_01', 'path_regression', 'treatment')['messages'],
                         saved['messages'])

    def test_sealed_prep_verifies_when_present(self):
        if prep4.OUT.exists():
            prep4.check(prep4.OUT)


class FeedbackWiringTest(unittest.TestCase):
    def payload(self, case, method):
        if not V3.exists():
            self.skipTest('v3 run not present')
        public, _, topology, base = load_public(ROOT, case, 'dev')
        directory = V3 / 'trials' / (case + '--' + method + '--0') / 'round-0'
        trial = {'method': method, 'records': [{'directory': str(directory)}]}
        initial = json.loads((V3 / 'initial' / (case + '.json')).read_text())
        return run4.next_payload(initial, trial, public, topology, base)[0]['messages'][-1]['content']

    def test_A2_gets_next_hop_findings_first_and_at_most_eight(self):
        body = json.loads(self.payload('dev_static_02', 'A2'))
        self.assertEqual(body['errors'][0]['tool'], 'next_hop_check')
        self.assertLessEqual(len(body['errors']), 8)
        self.assertLessEqual(sum(e['tool'] == 'next_hop_check' for e in body['errors']), run4.MAX_EXTRA)
        self.assertTrue(any(e['tool'] != 'next_hop_check' for e in body['errors']))

    def test_A1_is_still_literal_FAIL(self):
        self.assertEqual(self.payload('dev_static_02', 'A1'), 'FAIL')


if __name__ == '__main__':
    unittest.main()
