"""Public adjacency table: pure join of topology facts; no oracle."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
from a1_intent_routing import adjacency_table as at
from a1_intent_routing.benchmark import load_public


class TableTest(unittest.TestCase):
    def topo(self, cid):
        return load_public(ROOT, cid, 'dev')

    def test_triangle_pairs_are_mirrored_and_exclude_hosts(self):
        _, _, topology, _ = self.topo('dev_path_regression_01')
        rows = at.table(topology)
        self.assertEqual(sorted(rows), ['R1', 'R2', 'R3'])
        r1 = {r['neighbor']: r for r in rows['R1']}
        r2 = {r['neighbor']: r for r in rows['R2']}
        self.assertEqual(sorted(r1), ['R2', 'R3'])
        self.assertEqual(r1['R2']['neighbor_address'], '10.0.12.2')
        self.assertEqual(r1['R2']['own_address'], '10.0.12.1')
        self.assertEqual(r2['R1']['neighbor_address'], r1['R2']['own_address'])
        self.assertEqual(r2['R1']['link_subnet'], r1['R2']['link_subnet'])
        for items in rows.values():
            for r in items:
                self.assertNotEqual(r['neighbor_address'], r['own_address'])
                self.assertNotIn('neighbor_asn', r)

    def test_ebgp_adds_public_neighbor_asn_only_when_given(self):
        public, _, topology, _ = self.topo('dev_ebgp_prefix_01')
        asns = public['specification']['bgp']['asns']
        rows = at.table(topology, asns)
        chord = {r['neighbor']: r for r in rows['R5']}['R2']
        self.assertEqual((chord['neighbor_address'], chord['own_address']), ('10.6.7.1', '10.6.7.2'))
        self.assertEqual(chord['neighbor_asn'], asns['R2'])
        self.assertNotIn('neighbor_asn', at.table(topology)['R5'][0])

    def test_with_adjacency_inserts_after_topology_and_keeps_rest(self):
        import prepare_fresh_choice_dev_v2 as p2
        request = p2.initial('dev_path_regression_01', 'frr-system-v7-adjacency')
        _, _, topology, _ = self.topo('dev_path_regression_01')
        out = at.with_adjacency(request, topology)
        before, after = (json.loads(r['messages'][1]['content']) for r in (request, out))
        keys = list(after)
        self.assertEqual(keys.index('router_links'), keys.index('topology') + 1)
        after.pop('router_links')
        self.assertEqual(before, after)
        self.assertEqual(out['messages'][0], request['messages'][0])
        self.assertNotIn('router_links', request['messages'][1]['content'])


if __name__ == '__main__':
    sys.path[:0] = [str(ROOT / 'ops')]
    unittest.main()
