from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
from bgp_plan_controls import positive
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.bgp_export_witness import feedback


class ExportWitnessTest(unittest.TestCase):
    def setUp(self):
        self.public, self.topology, _, _ = load_case(ROOT, 'dev_ebgp_prefix_01')
        self.plan = positive(self.public, self.topology)
        for d in self.plan['devices']:
            for p in d['peers']:
                p['export'] = 'none'
        self.report = audit(self.plan, self.public, self.topology, profile=PROFILE)

    def test_qualified_coordinates_and_honest_provenance(self):
        before = deepcopy(self.plan)
        result = json.loads(feedback('A2', self.report, self.plan, self.public, self.topology))
        witness = result['export_witness']
        rows = witness['bindings']
        self.assertEqual(len(rows), 14)
        self.assertEqual(len({(r['device'], r['peer_id']) for r in rows}), 14)
        self.assertTrue(all(r['bound_policy'] == 'none' and r['direction'] == 'export' for r in rows))
        self.assertTrue(all(x['action'] == 'deny' for r in rows for x in r['ir_decisions'].values()))
        self.assertIn('not actual advertisements', witness['coverage'])
        self.assertEqual(self.plan, before)

    def test_changed_candidate_cannot_reuse_stale_report(self):
        changed = deepcopy(self.plan)
        changed['devices'][0]['asn'] = 42
        with self.assertRaises(ValueError):
            feedback('A2', self.report, changed, self.public, self.topology)

    def test_a1_stays_literal_and_baseline_has_no_feedback(self):
        self.assertEqual(feedback('A1', self.report, self.plan, self.public, self.topology), 'FAIL')
        with self.assertRaises(ValueError):
            feedback('B1', self.report, self.plan, self.public, self.topology)
