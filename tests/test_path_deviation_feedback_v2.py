import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing import path_deviation_feedback_v2 as pd  # noqa: E402
from a1_intent_routing.benchmark import load_public  # noqa: E402


class PathDeviationV2Test(unittest.TestCase):
    def setUp(self):
        _, _, self.topo, _ = load_public(ROOT, 'dev_static_01', 'dev')  # triangle3, dev only

    def test_static_lab_path(self):
        configs = {'R1': 'hostname R1\nip route 192.168.2.0/24 10.0.12.2\n'}
        result = {'errors': [{'tool': 'lab_ping_tester', 'property': 'intent.path',
                              'expected': ['H1', 'R1', 'R3', 'R2', 'H2'], 'observed': ['H1', 'R1', 'R2', 'H2']}]}
        f = pd.findings(configs, self.topo, result)
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0]['device'], 'R1')
        self.assertEqual(f[0]['expected']['next_node'], 'R3')
        self.assertEqual(f[0]['observed']['static_routes_for_destination'], ['ip route 192.168.2.0/24 10.0.12.2'])
        self.assertNotIn('ospf_interface_costs', f[0]['observed'])

    def test_batfish_trace_and_ospf_cost(self):
        r3 = 'hostname R3\ninterface eth1\n ip ospf cost 10\nexit\ninterface eth2\n ip ospf cost 10\nexit\nrouter ospf\nexit\n'
        result = {'errors': [{'tool': 'batfish_verifier', 'property': 'traffic:0:path',
                              'expected': ['H3', 'R3', 'R1', 'R2', 'H2'],
                              'observed': [{'count': 1, 'traces': [{'path': ['h3', 'r3', 'r2', 'h2']}]}]}]}
        f = pd.findings({'R3': r3}, self.topo, result)
        self.assertEqual(f[0]['device'], 'R3')
        self.assertEqual(f[0]['observed']['next_node_used'], 'R2')
        self.assertIn('ospf_total_cost_required_path', f[0]['observed'])

    def test_no_finding_when_path_matches_or_not_path(self):
        ok = {'errors': [{'property': 'intent.path', 'expected': ['H1', 'R1', 'R2', 'H2'], 'observed': ['H1', 'R1', 'R2', 'H2']},
                         {'property': 'intent.reachability', 'expected': True, 'observed': False}]}
        self.assertEqual(pd.findings({}, self.topo, ok), [])

    def test_no_case_identity_in_module(self):
        text = (ROOT / 'src/a1_intent_routing/path_deviation_feedback_v2.py').read_text()
        for word in ('evaluation_', 'dev_', 'extension_', 'oracle.json', 'reference/'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
