from copy import deepcopy
import unittest
from a1_intent_routing.bgp_origin_adaptation import apply, OriginScopeError
from a1_intent_routing.bgp_rule_edit import VERSION
from a1_intent_routing.bgp_coverage_advisory import nonorigin_signature


class OriginAdaptationTest(unittest.TestCase):
    def setUp(self):
        self.source = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R2', 'asn': 65002, 'originate': ['192.168.2.0/24'], 'peers': []}]}

    def test_literal_wrong_prefix_is_preserved_not_inferred(self):
        before = deepcopy(self.source)
        out = apply(self.source, {'version': VERSION, 'actions': [
            {'op': 'set_originate', 'device_id': 'R2', 'prefixes': ['198.18.0.0/24']}]})
        self.assertEqual(out['devices'][0]['originate'], ['198.18.0.0/24'])
        self.assertEqual(nonorigin_signature(out), nonorigin_signature(self.source))
        self.assertEqual(self.source, before)

    def test_nonorigin_action_rejected_even_when_noop(self):
        with self.assertRaises(OriginScopeError):
            apply(self.source, {'version': VERSION, 'actions': [
                {'op': 'set_asn', 'device_id': 'R2', 'asn': 65002}]})

    def test_empty_actions_do_not_remove_unsupported_prefix_implicitly(self):
        self.assertEqual(apply(self.source, {'version': VERSION, 'actions': []}), self.source)
