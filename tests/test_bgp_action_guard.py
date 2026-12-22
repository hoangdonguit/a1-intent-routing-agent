from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
from bgp_plan_controls import positive
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_action_guard import stage, feedback, RejectedTransaction, UnsupportedGuard
from a1_intent_routing.bgp_actions import VERSION


class PublicActionGuardTest(unittest.TestCase):
    def setUp(self):
        self.public, self.topology, self.base, _ = load_case(ROOT, 'dev_ebgp_prefix_02')
        self.parent = positive(self.public, self.topology)

    def transaction(self, *actions):
        return {'version': VERSION, 'actions': list(actions)}

    def test_wrong_asn_rejects_whole_transaction_and_keeps_parent(self):
        before = deepcopy(self.parent)
        with self.assertRaises(RejectedTransaction) as error:
            stage(self.parent, self.transaction({'op': 'set_asn', 'device_id': 'R1', 'asn': 42},
                  {'op': 'set_originate', 'device_id': 'R2', 'prefixes': ['198.18.0.0/24']}),
                  self.public, self.topology)
        self.assertEqual(before, self.parent)
        self.assertIn('fixed_asn', [e['property'] for e in error.exception.report['errors']])

    def test_literal_valid_edit_is_not_rewritten(self):
        row = self.parent['devices'][0]
        prefix = row['originate'][0]
        out, report = stage(self.parent, self.transaction(
            {'op': 'set_originate', 'device_id': row['id'], 'prefixes': [prefix, '198.18.0.0/24']}),
            self.public, self.topology)
        self.assertEqual(out['devices'][0]['originate'], [prefix, '198.18.0.0/24'])
        self.assertEqual(report['status'], 'pass')
        self.assertIn('full intent', report['not_verified'])

    def test_policy_leak_still_requires_mandatory_verifier(self):
        policy = deepcopy(self.parent['policies'][1])
        policy['rules'] = []
        out, report = stage(self.parent, self.transaction({'op': 'put_policy', 'policy': policy}),
                            self.public, self.topology)
        self.assertEqual(out['policies'][1], policy)
        self.assertIn('actual advertised routes', report['not_verified'])

    def test_a1_is_literal_a2_only_public_failures(self):
        with self.assertRaises(RejectedTransaction) as error:
            stage(self.parent, self.transaction({'op': 'set_asn', 'device_id': 'R1', 'asn': 42}),
                  self.public, self.topology)
        report = error.exception.report
        self.assertEqual(feedback('A1', report), 'FAIL')
        text = feedback('A2', report)
        self.assertIn('fixed_asn', text)
        self.assertIn('65001', text)
        with self.assertRaises(ValueError):
            feedback('B1', report)

    def test_unsupported_profile_never_silently_passes(self):
        with self.assertRaises(UnsupportedGuard):
            stage(self.parent, self.transaction(), self.public, self.topology, profile='unknown')
