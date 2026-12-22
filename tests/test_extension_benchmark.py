"""M6 extension generator: offline checks."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'src')]
import build_extension_benchmark as gen
import validate_extension_benchmark as val


class ExtensionTest(unittest.TestCase):
    def test_set_validates(self):
        result = val.validate(ROOT / 'data/extension')
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['counts'], {g: 8 for g in ('static', 'ospf', 'ebgp_prefix', 'path_regression')})

    def test_no_overlap_with_locked_benchmark_ids(self):
        ids = {p.parent.name for p in (ROOT / 'data/benchmark').glob('*/*/public.json')}
        ext = {p.parent.name for p in (ROOT / 'data/extension').glob('*/public.json')}
        self.assertFalse(ids & ext)

    def test_dijkstra_unique_shortest(self):
        costs = {frozenset(('R1', 'R2')): 100, frozenset(('R2', 'R3')): 100, frozenset(('R1', 'R3')): 10}
        nodes = ['R1', 'R2', 'R3']
        self.assertTrue(gen.shortest_unique(['R1', 'R2'], costs, nodes))        # 100 < 10 + 100
        self.assertFalse(gen.shortest_unique(['R1', 'R3', 'R2'], costs, nodes))  # 110 > 100
        even = {frozenset(('R1', 'R2')): 20, frozenset(('R2', 'R3')): 10, frozenset(('R1', 'R3')): 10}
        self.assertFalse(gen.shortest_unique(['R1', 'R2'], even, nodes))        # tie with R1-R3-R2: not unique


if __name__ == '__main__':
    unittest.main()
