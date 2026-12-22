from copy import deepcopy
import unittest
from a1_intent_routing.bgp_prefix_edit import apply, VERSION
from a1_intent_routing.bgp_coverage_advisory import nonorigin_signature
from a1_intent_routing.bgp_plan import PlanError


class PrefixEditTest(unittest.TestCase):
    def setUp(self):
        self.source = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R2', 'asn': 65002, 'originate': ['10.6.2.0/30', '192.168.2.0/24'], 'peers': []}]}

    def wire(self, op, prefix):
        return {'version': VERSION, 'actions': [{'op': op, 'device_id': 'R2', 'prefix': prefix}]}

    def test_removes_only_literal_model_prefix_and_preserves_protected_fields(self):
        before = deepcopy(self.source)
        out = apply(self.source, self.wire('remove_origin_prefix', '10.6.2.0/30'))
        self.assertEqual(out['devices'][0]['originate'], ['192.168.2.0/24'])
        self.assertEqual(nonorigin_signature(out), nonorigin_signature(before))
        self.assertEqual(self.source, before)

    def test_empty_actions_never_remove_gap(self):
        self.assertEqual(apply(self.source, {'version': VERSION, 'actions': []}), self.source)

    def test_missing_prefix_or_bad_addition_are_rejected(self):
        for op, prefix in [('remove_origin_prefix', '198.18.0.0/24'), ('add_origin_prefix', 'bad'),
                           ('add_origin_prefix', '10.6.2.0/30')]:
            with self.assertRaises(PlanError):
                apply(self.source, self.wire(op, prefix))
