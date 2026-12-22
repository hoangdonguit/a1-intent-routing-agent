from copy import deepcopy
import unittest
from a1_intent_routing.bgp_inline_policy_v2 import normalize, apply
from a1_intent_routing.bgp_inline_policy import VERSION
from a1_intent_routing.bgp_plan import PlanError


def decide(policy, prefix):
    return next((r['action'] for r in policy['rules'] if r['prefix'] == prefix), policy['default'])


class UniformFoldTest(unittest.TestCase):
    def test_equivalence_on_all_tested_prefix_classes_for_both_actions(self):
        for default in ('permit', 'deny'):
            policy = {'rules': [{'prefix': '192.0.2.0/24', 'action': default},
                                {'prefix': '198.51.100.0/24', 'action': default}], 'default': default}
            folded = normalize(policy, [])
            self.assertEqual(folded, {'rules': [], 'default': default})
            for prefix in ('192.0.2.0/24', '198.51.100.0/24', '203.0.113.0/24'):
                self.assertEqual(decide(policy, prefix), decide(folded, prefix))

    def test_mixed_rules_order_and_invalid_redundant_prefix_not_hidden(self):
        policy = {'rules': [{'prefix': '192.0.2.0/24', 'action': 'deny'},
                            {'prefix': '192.0.2.0/24', 'action': 'permit'}], 'default': 'permit'}
        self.assertEqual(normalize(policy, []), policy)
        with self.assertRaises(PlanError):
            normalize({'rules': [{'prefix': 'bad', 'action': 'permit'}], 'default': 'permit'}, [])

    def test_two_uniform_lists_use_one_policy_without_changing_parent(self):
        source = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R1', 'asn': 65001, 'originate': [], 'peers': [
                {'id': 'R2', 'address': '10.0.0.2', 'remote_as': 65002, 'ipv4': True, 'import': 'none', 'export': 'none'}]}]}
        before = deepcopy(source)
        wire = {'version': VERSION, 'actions': [
            {'op': 'set_peer_policy', 'device_id': 'R1', 'peer_id': 'R2', 'direction': direction,
             'policy': {'rules': [{'prefix': prefix, 'action': 'permit'}], 'default': 'permit'}}
            for direction, prefix in [('import', '192.0.2.0/24'), ('export', '198.51.100.0/24')]]}
        result = apply(source, wire)
        self.assertEqual(len(result['policies']), 1)
        self.assertEqual(result['policies'][0]['default'], 'permit')
        self.assertEqual(source, before)
