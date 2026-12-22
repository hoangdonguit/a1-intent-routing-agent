from copy import deepcopy
import unittest
from a1_intent_routing.bgp_inline_policy import apply, VERSION, policy_decisions, resolved_view
from a1_intent_routing.bgp_plan import render, PlanError


class InlinePolicyTest(unittest.TestCase):
    def setUp(self):
        self.plan = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R1', 'asn': 65001, 'originate': ['192.0.2.0/24'], 'peers': [
                {'id': 'R2', 'address': '10.0.0.2', 'remote_as': 65002,
                 'ipv4': True, 'import': 'none', 'export': 'none'}]}]}
        self.allow = {'rules': [], 'default': 'permit'}

    def patch(self, *actions):
        return {'version': VERSION, 'actions': list(actions)}

    def binding(self, policy, direction='export', peer_id='R2'):
        return {'op': 'set_peer_policy', 'device_id': 'R1', 'peer_id': peer_id,
                'direction': direction, 'policy': policy}

    def test_explicit_permit_is_attached_without_model_selecting_policy_id(self):
        out = apply(self.plan, self.patch(self.binding(self.allow)))
        peer = out['devices'][0]['peers'][0]
        self.assertNotEqual(peer['export'], 'none')
        chosen = next(p for p in out['policies'] if p['id'] == peer['export'])
        self.assertEqual(policy_decisions(chosen), self.allow)
        text = render(out, {'R1': 'hostname R1\n'})['R1']
        self.assertIn('route-map IR_' + chosen['id'] + ' permit 65000', text)
        self.assertIn('neighbor 10.0.0.2 route-map IR_' + chosen['id'] + ' out', text)

    def test_wrong_deny_and_rule_order_are_preserved(self):
        policy = {'rules': [{'prefix': '192.0.2.0/24', 'action': 'deny'},
                            {'prefix': '192.0.2.0/24', 'action': 'permit'}], 'default': 'deny'}
        out = apply(self.plan, self.patch(self.binding(policy)))
        self.assertEqual(policy_decisions(out['policies'][0]), policy)
        text = render(out, {'R1': 'hostname R1\n'})['R1']
        self.assertIn(' deny 10', text)
        self.assertIn(' permit 20', text)
        self.assertIn(' deny 65000', text)

    def test_exact_policy_sharing_and_no_parent_mutation(self):
        before = deepcopy(self.plan)
        out = apply(self.plan, self.patch(self.binding(self.allow), self.binding(self.allow, 'import')))
        self.assertEqual(len(out['policies']), 1)
        self.assertEqual(out['devices'][0]['peers'][0]['import'], out['devices'][0]['peers'][0]['export'])
        self.assertEqual(self.plan, before)

    def test_new_peer_requires_both_explicit_policies_and_keeps_wrong_asn(self):
        peer = {'id': 'wrong', 'address': '10.0.0.1', 'remote_as': 99, 'ipv4': True,
                'import_policy': self.allow, 'export_policy': {'rules': [], 'default': 'deny'}}
        out = apply(self.plan, self.patch({'op': 'put_peer', 'device_id': 'R1', 'peer': peer}))
        result = out['devices'][0]['peers'][1]
        self.assertEqual(result['remote_as'], 99)
        self.assertEqual(result['address'], '10.0.0.1')
        self.assertEqual(len(out['policies']), 2)
        del peer['export_policy']
        with self.assertRaises(PlanError):
            apply(self.plan, self.patch({'op': 'put_peer', 'device_id': 'R1', 'peer': peer}))

    def test_unknown_peer_invalid_prefix_and_old_binding_contract_rejected(self):
        before = deepcopy(self.plan)
        cases = [self.binding(self.allow, peer_id='missing'),
                 self.binding({'rules': [{'prefix': 'bad', 'action': 'permit'}], 'default': 'permit'}),
                 {'op': 'set_binding', 'device_id': 'R1', 'peer_id': 'R2', 'direction': 'export', 'policy_id': 'none'}]
        for action in cases:
            with self.assertRaises(PlanError):
                apply(self.plan, self.patch(action))
        self.assertEqual(self.plan, before)

    def test_resolved_source_view_does_not_attach_a_policy_or_guess_profile(self):
        from a1_intent_routing.bgp_public_precheck import PROFILE
        before = deepcopy(self.plan)
        view = resolved_view(self.plan, PROFILE)
        self.assertEqual(view['devices'][0]['peers'][0]['export_policy'], {'rules': [], 'default': 'deny'})
        self.assertEqual(self.plan, before)
        self.assertEqual(apply(self.plan, self.patch()), self.plan)
        with self.assertRaises(PlanError):
            resolved_view(self.plan, 'unknown')
