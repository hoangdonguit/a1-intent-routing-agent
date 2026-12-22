"""A2 path-deviation findings: offline, generic."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.contracts import Topology
from a1_intent_routing import path_deviation_feedback as pdf

TOP = Topology.from_dict(json.loads((ROOT / 'topologies/triangle3.json').read_text()))


def result(expected, observed, tool='lab_ping_tester', prop='intent.path'):
    return {'status': 'fail', 'errors': [{'tool': tool, 'property': prop, 'expected': expected, 'observed': observed}]}


class DeviationTest(unittest.TestCase):
    def test_extra_hop_is_located_at_first_divergence(self):
        (f,) = pdf.findings(result(['H1', 'R1', 'R2', 'H2'], ['H1', 'R1', 'R3', 'R2', 'H2']), TOP)
        self.assertEqual((f['device'], f['expected'], f['observed']), ('R1', 'R2', 'R3'))
        self.assertEqual(f['detail']['required_next_router_addresses'], [{'interface': 'eth1', 'address': '10.0.12.2'}])

    def test_no_finding_without_delivery_or_when_paths_agree(self):
        self.assertEqual(pdf.findings(result(['H1', 'R1', 'R2', 'H2'], []), TOP), [])
        self.assertEqual(pdf.findings(result(['H1', 'R1', 'R2', 'H2'], ['H1', 'R1', 'R2', 'H2']), TOP), [])
        self.assertEqual(pdf.findings(result(['H1', 'R1', 'R2', 'H2'], {'captured_paths': []}), TOP), [])

    def test_only_lab_path_errors_are_used(self):
        r = result(['H1', 'R1', 'R2', 'H2'], ['H1', 'R1', 'R3', 'R2', 'H2'], tool='batfish_verifier', prop='traffic:0:path')
        self.assertEqual(pdf.findings(r, TOP), [])

    def test_no_oracle_wording(self):
        text = json.dumps(pdf.findings(result(['H1', 'R1', 'R2', 'H2'], ['H1', 'R1', 'R3', 'R2', 'H2']), TOP))
        for forbidden in ('reference', 'oracle', 'solution'):
            self.assertNotIn(forbidden, text)

    def test_saved_v4_trial_when_present(self):
        path = ROOT / 'runs/fresh-choice-dev-v4-20261209-01/trials/dev_path_regression_01--A2--0/round-1/result.json'
        if not path.exists():
            self.skipTest('v4 run not present')
        (f,) = pdf.findings(json.loads(path.read_text()), TOP)
        self.assertEqual((f['device'], f['expected'], f['observed']), ('R1', 'R2', 'R3'))


if __name__ == '__main__':
    unittest.main()
