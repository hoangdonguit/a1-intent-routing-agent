from copy import deepcopy
import unittest
from a1_intent_routing.bgp_rule_edit import apply, VERSION
from a1_intent_routing.bgp_plan import PlanError
from a1_intent_routing.bgp_public_precheck import policy_action


class RuleEditTest(unittest.TestCase):
    def setUp(self):
        self.source = {'version': 'bgp-plan-v1', 'policies': [{'id': 'shared', 'rules': [
            {'id': 'first', 'prefix': '192.0.2.0/24', 'action': 'deny'},
            {'id': 'second', 'prefix': '198.51.100.0/24', 'action': 'deny'}], 'default': 'permit'}],
            'devices': [{'id': 'R1', 'asn': 65001, 'originate': [], 'peers': [
                {'id': p, 'address': addr, 'remote_as': 65002, 'ipv4': True, 'import': 'shared', 'export': 'shared'}
                for p, addr in [('R2', '10.0.0.2'), ('R3', '10.0.1.2')]]}]}

    def patch(self, action='permit', peer='R2', prefix='192.0.2.0/24'):
        return {'version': VERSION, 'actions': [{'op': 'set_peer_prefix_action', 'device_id': 'R1',
            'peer_id': peer, 'direction': 'import', 'prefix': prefix, 'action': action}]}

    def test_shared_policy_not_mutated_and_only_target_decision_changes(self):
        before = deepcopy(self.source)
        result = apply(self.source, self.patch())
        peers = result['devices'][0]['peers']
        self.assertEqual(policy_action(result, peers[0]['import'], '192.0.2.0/24'), 'permit')
        self.assertEqual(policy_action(result, peers[0]['import'], '198.51.100.0/24'), 'deny')
        self.assertEqual(policy_action(result, peers[1]['import'], '192.0.2.0/24'), 'deny')
        self.assertEqual(peers[0]['export'], 'shared')
        self.assertEqual(self.source, before)

    def test_wrong_deny_is_not_corrected(self):
        result = apply(self.source, self.patch('deny'))
        self.assertEqual(policy_action(result, result['devices'][0]['peers'][0]['import'], '192.0.2.0/24'), 'deny')

    def test_missing_rule_or_peer_rejected_without_insertion(self):
        for patch in (self.patch(peer='missing'), self.patch(prefix='203.0.113.0/24')):
            with self.assertRaises(PlanError):
                apply(self.source, patch)

    def test_first_matching_rule_only(self):
        self.source['policies'][0]['rules'].append({'id': 'later', 'prefix': '192.0.2.0/24', 'action': 'deny'})
        result = apply(self.source, self.patch())
        self.assertEqual(policy_action(result, result['devices'][0]['peers'][0]['import'], '192.0.2.0/24'), 'permit')
