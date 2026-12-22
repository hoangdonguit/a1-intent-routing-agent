"""Fresh-choice v5 wiring: A2 path-deviation findings. Offline; no model, no lab."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v5 as prep5
import run_fresh_choice_dev_v5 as run5
from a1_intent_routing.benchmark import load_public

V4 = ROOT / 'runs/fresh-choice-dev-v4-20261209-01'


class PrepTest(unittest.TestCase):
    def test_payloads_equal_v4_and_arms_identical(self):
        for e in p2.dev_entries():
            a, b = (prep5.request(e['case_id'], e['task_group'], arm) for arm in ('control', 'treatment'))
            self.assertEqual(a, b)
            if V4.exists() and e['task_group'] in ('static', 'path_regression'):
                saved = json.loads((V4 / 'initial' / (e['case_id'] + '.json')).read_text())
                self.assertEqual(a, saved)

    def test_sealed_prep_verifies_when_present(self):
        if prep5.OUT.exists():
            prep5.check(prep5.OUT)


class WiringTest(unittest.TestCase):
    def payload(self, method):
        if not V4.exists():
            self.skipTest('v4 run not present')
        case = 'dev_path_regression_01'
        public, _, topology, base = load_public(ROOT, case, 'dev')
        trial = {'method': method, 'records': [{'directory': str(V4 / 'trials' / (case + '--' + method + '--0') / 'round-1')}]}
        initial = json.loads((V4 / 'initial' / (case + '.json')).read_text())
        # round-1 of the saved trajectory is the repair whose result carries the path mismatch
        return run5.next_payload(initial, trial, public, topology, base)[0]['messages'][-1]['content']

    def test_A2_gets_path_deviation_first_and_at_most_eight(self):
        body = json.loads(self.payload('A2'))
        self.assertEqual(body['errors'][0]['tool'], 'path_deviation')
        self.assertEqual((body['errors'][0]['device'], body['errors'][0]['expected']), ('R1', 'R2'))
        self.assertLessEqual(len(body['errors']), 8)

    def test_A1_is_still_literal_FAIL(self):
        self.assertEqual(self.payload('A1'), 'FAIL')


if __name__ == '__main__':
    unittest.main()
