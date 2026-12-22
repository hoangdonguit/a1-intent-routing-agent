"""Fresh-choice v12: eBGP L0, A2 findings gain peer_link_check; A1/B1 payloads untouched. Offline."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v12 as run12
import run_fresh_choice_dev_v2 as runner
from a1_intent_routing.benchmark import load_public

TRIALS = ROOT / 'runs/fresh-choice-dev-v11-20261211-01/trials'


@unittest.skipUnless(TRIALS.exists(), 'v11 run absent')
class V12Test(unittest.TestCase):
    def build(self, method):
        cid = 'dev_ebgp_prefix_01'
        public, _, topology, base = load_public(ROOT, cid, 'dev')
        initial = json.loads((ROOT / 'runs/fresh-choice-dev-v11-prep-20261211-01/initial-treatment' / (cid + '.json')).read_text())
        trial = {'method': method, 'case_id': cid, 'key': 'x', 'parent': None,
                 'records': [{'directory': str(TRIALS / 'dev_ebgp_prefix_01--B1--1/round-0')}]}
        return run12.next_payload(initial, trial, public, topology, base)[0]

    def test_a2_gets_peer_finding_first(self):
        body = json.loads(self.build('A2')['messages'][-1]['content'])
        self.assertEqual(body['findings'][0]['tool'], 'peer_link_check')
        self.assertLessEqual(len(body['findings']), 8)

    def test_a1_is_literal_fail(self):
        self.assertEqual(self.build('A1')['messages'][-1]['content'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
