from copy import deepcopy
import unittest
from a1_intent_routing.bgp_actions import apply, VERSION, schema
from a1_intent_routing.bgp_plan import PlanError, render


class ActionsTest(unittest.TestCase):
    def setUp(self):
        self.plan = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R1', 'asn': 65001, 'originate': ['192.0.2.0/24'], 'peers': []},
            {'id': 'R2', 'asn': 65002, 'originate': [], 'peers': []}]}
        self.peer = {'id': 'R2', 'address': '10.0.0.2', 'remote_as': 65002,
                     'ipv4': True, 'import': 'none', 'export': 'none'}

    def update(self, *actions):
        return {'version': VERSION, 'actions': list(actions)}

    def test_wrong_decisions_are_not_rescued(self):
        bad = dict(self.peer, address='10.0.0.1', remote_as=99)
        result = apply(self.plan, self.update(
            {'op': 'set_asn', 'device_id': 'R1', 'asn': 42},
            {'op': 'put_peer', 'device_id': 'R1', 'peer': bad},
            {'op': 'set_originate', 'device_id': 'R1', 'prefixes': ['198.18.0.0/24']}))
        self.assertEqual(result['devices'][0]['asn'], 42)
        self.assertEqual(result['devices'][0]['peers'], [bad])
        self.assertEqual(result['devices'][0]['originate'], ['198.18.0.0/24'])
        self.assertEqual(result['devices'][1], self.plan['devices'][1])
        base = {d['id']: 'hostname ' + d['id'] + '\n' for d in self.plan['devices']}
        self.assertTrue(render(result, base)['R1'].startswith(base['R1']))

    def test_policy_binding_can_precede_definition_without_auto_fill(self):
        result = apply(self.plan, self.update(
            {'op': 'put_peer', 'device_id': 'R1', 'peer': self.peer},
            {'op': 'set_binding', 'device_id': 'R1', 'peer_id': 'R2', 'direction': 'export', 'policy_id': 'out'},
            {'op': 'put_policy', 'policy': {'id': 'out', 'rules': [], 'default': 'permit'}}))
        self.assertEqual(result['devices'][0]['peers'][0]['export'], 'out')
        self.assertEqual(result['policies'][0]['default'], 'permit')

    def test_failed_transaction_never_mutates_parent_or_guesses_peer(self):
        before = deepcopy(self.plan)
        with self.assertRaises(PlanError):
            apply(self.plan, self.update({'op': 'set_asn', 'device_id': 'R1', 'asn': 42},
                {'op': 'set_binding', 'device_id': 'R2', 'peer_id': 'missing', 'direction': 'export', 'policy_id': 'none'}))
        self.assertEqual(before, self.plan)

    def test_unknown_ids_injection_and_undefined_policy_rejected(self):
        for action in [
            {'op': 'set_asn', 'device_id': 'R9', 'asn': 42},
            {'op': 'set_originate', 'device_id': 'R1', 'prefixes': ['bad\nrouter bgp 1']},
            {'op': 'put_peer', 'device_id': 'R1', 'peer': dict(self.peer, export='undefined')},
            {'op': 'execute', 'command': 'anything'},
        ]:
            with self.assertRaises(PlanError):
                apply(self.plan, self.update(action))

    def test_noop_and_deletions_are_literal(self):
        self.assertEqual(apply(self.plan, self.update()), self.plan)
        parent = apply(self.plan, self.update({'op': 'put_peer', 'device_id': 'R1', 'peer': self.peer}))
        self.assertEqual(apply(parent, self.update({'op': 'remove_peer', 'device_id': 'R1', 'peer_id': 'R2'})), self.plan)
        with self.assertRaises(PlanError):
            apply(parent, self.update({'op': 'remove_policy', 'policy_id': 'absent'}))

    def test_bad_rule_order_and_permit_are_preserved(self):
        policy = {'id': 'p', 'rules': [
            {'id': 'a', 'prefix': '192.0.2.0/24', 'action': 'permit'},
            {'id': 'b', 'prefix': '192.0.2.0/24', 'action': 'deny'}], 'default': 'permit'}
        result = apply(self.plan, self.update({'op': 'put_policy', 'policy': policy}))
        self.assertEqual(result['policies'], [policy])


if __name__ == '__main__':
    unittest.main()
