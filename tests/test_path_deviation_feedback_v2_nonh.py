import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing import path_deviation_feedback_v2 as full  # noqa: E402
from a1_intent_routing import path_deviation_feedback_v2_nonh as nonh  # noqa: E402
from a1_intent_routing.benchmark import load_public  # noqa: E402


class PathDeviationNoNextHopTest(unittest.TestCase):
    def setUp(self):
        _, _, self.topo, _ = load_public(ROOT, 'dev_static_01', 'dev')  # triangle3, dev only
        self.configs = {'R1': 'hostname R1\nip route 192.168.2.0/24 10.0.12.2\n'}
        self.result = {'errors': [{'tool': 'lab_ping_tester', 'property': 'intent.path',
                                   'expected': ['H1', 'R1', 'R3', 'R2', 'H2'], 'observed': ['H1', 'R1', 'R2', 'H2']}]}

    def test_only_next_hop_fields_removed(self):
        a = full.findings(self.configs, self.topo, self.result)
        b = nonh.findings(self.configs, self.topo, self.result)
        self.assertIn('next_hop_address', a[0]['expected'])
        self.assertNotIn('next_hop_address', b[0]['expected'])
        self.assertNotIn('out_interface', b[0]['expected'])
        for key in nonh.DROPPED:
            a[0]['expected'].pop(key)
        self.assertEqual(a, b)
        self.assertEqual(b[0]['expected']['next_node'], 'R3')

    def test_empty_stays_empty(self):
        self.assertEqual(nonh.findings({}, self.topo, {'errors': []}), [])


if __name__ == '__main__':
    unittest.main()
