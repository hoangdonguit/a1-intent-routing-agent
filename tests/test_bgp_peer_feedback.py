"""bgp_peer_feedback on saved v11 dev candidates (offline, read-only)."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src')]
from a1_intent_routing import bgp_peer_feedback as bf
from a1_intent_routing.benchmark import load_public

RUN = ROOT / 'runs/fresh-choice-dev-v11-20261211-01/trials'


def configs(trial):
    return {p.stem: p.read_text() for p in (RUN / trial / 'round-0/configs').glob('*.conf')}


class PeerFeedbackTest(unittest.TestCase):
    @unittest.skipUnless(RUN.exists(), 'v11 run absent')
    def test_flags_the_graded_device_on_failed_candidates(self):
        for cid, trial in (('dev_ebgp_prefix_01', 'dev_ebgp_prefix_01--B1--1'), ('dev_ebgp_prefix_02', 'dev_ebgp_prefix_02--B1--0')):
            public, _, topology, _ = load_public(ROOT, cid, 'dev')
            found = bf.findings(configs(trial), topology, public['specification']['bgp']['asns'])
            self.assertIn('R5', {f['device'] for f in found}, trial)  # may also flag a second wrong peer the grader did not reach

    @unittest.skipUnless((ROOT / 'runs/fresh-choice-dev-v10-20261211-01/trials').exists(), 'v10 run absent')
    def test_no_findings_on_passing_candidates(self):
        base = ROOT / 'runs/fresh-choice-dev-v10-20261211-01/trials'
        for cid, trial in (('dev_ebgp_prefix_01', 'dev_ebgp_prefix_01--B1--0'), ('dev_ebgp_prefix_02', 'dev_ebgp_prefix_02--B1--0')):
            public, _, topology, _ = load_public(ROOT, cid, 'dev')
            cfg = {p.stem: p.read_text() for p in (base / trial / 'round-0/configs').glob('*.conf')}
            self.assertEqual(bf.findings(cfg, topology, public['specification']['bgp']['asns']), [])

    def test_no_case_identifiers_in_module(self):
        text = (ROOT / 'src/a1_intent_routing/bgp_peer_feedback.py').read_text()
        for word in ('dev_ebgp', 'R5', '10.6.'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
