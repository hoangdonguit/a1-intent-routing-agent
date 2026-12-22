"""A2 next-hop findings: offline, generic."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.contracts import Topology
from a1_intent_routing import static_next_hop_feedback as nh

TOP = Topology.from_dict(json.loads((ROOT / 'topologies/triangle3.json').read_text()))
BASE = 'hostname {n}\nservice integrated-vtysh-config\n'


class NextHopTest(unittest.TestCase):
    def test_valid_adjacent_routes_are_not_flagged(self):
        configs = {'R1': BASE.format(n='R1') + 'ip route 192.168.2.0/24 10.0.12.2\nip route 192.168.3.0/24 10.0.13.2\n'}
        self.assertEqual(nh.findings(configs, TOP), [])

    def test_non_adjacent_next_hop_is_flagged_with_neighbor_addresses(self):
        configs = {'R1': BASE.format(n='R1') + 'ip route 192.168.2.0/24 10.0.23.1\n'}
        (found,) = nh.findings(configs, TOP)
        self.assertEqual((found['device'], found['property']), ('R1', 'next_hop_connected'))
        self.assertFalse(found['observed']['next_hop_is_local_address'])
        self.assertEqual({r['neighbor']: r['neighbor_address'] for r in found['observed']['neighbor_addresses']},
                         {'R2': '10.0.12.2', 'R3': '10.0.13.2'})

    def test_own_address_is_flagged_as_local(self):
        configs = {'R1': BASE.format(n='R1') + 'ip route 192.168.2.0/24 10.0.12.1\n'}
        (found,) = nh.findings(configs, TOP)
        self.assertTrue(found['observed']['next_hop_is_local_address'])

    def test_output_is_generic_no_oracle_fields(self):
        configs = {'R2': BASE.format(n='R2') + 'ip route 192.168.1.0/24 10.0.13.1\n'}
        text = json.dumps(nh.findings(configs, TOP))
        for forbidden in ('reference', 'oracle', 'solution', 'required_path'):
            self.assertNotIn(forbidden, text)


if __name__ == '__main__':
    unittest.main()
