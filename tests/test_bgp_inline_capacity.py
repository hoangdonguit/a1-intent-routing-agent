from copy import deepcopy
import unittest
from a1_intent_routing.bgp_inline_compiler_v3 import apply, render, validate
from a1_intent_routing.bgp_inline_policy import VERSION
from a1_intent_routing.bgp_plan import PlanError, render as legacy_render


class InlineCapacityTest(unittest.TestCase):
    def setUp(self):
        self.source = {'version': 'bgp-plan-v1', 'policies': [
            {'id': 'p' + str(i), 'rules': [], 'default': 'permit' if i % 2 else 'deny'} for i in range(9)],
            'devices': [{'id': 'R1', 'asn': 65001, 'originate': [], 'peers': [
                {'id': 'R2', 'address': '10.0.0.2', 'remote_as': 65002, 'ipv4': True,
                 'import': 'p1', 'export': 'p0'}]}]}

    def test_large_plan_projects_references_only_and_preserves_binding_decisions(self):
        before = deepcopy(self.source)
        base = {'R1': 'hostname R1\n'}
        text = render(self.source, base)['R1']
        self.assertTrue(text.startswith(base['R1']))
        self.assertIn('route-map IR_p1 permit', text)
        self.assertIn('route-map IR_p0 deny', text)
        self.assertNotIn('IR_p8', text)
        self.assertEqual(self.source, before)

    def test_small_plan_is_legacy_byte_exact(self):
        self.source['policies'] = self.source['policies'][:2]
        base = {'R1': 'hostname R1\n'}
        self.assertEqual(render(self.source, base), legacy_render(self.source, base))

    def test_invalid_unreferenced_policy_and_duplicates_are_not_ignored(self):
        for kind in ('prefix', 'duplicate', 'undefined'):
            value = deepcopy(self.source)
            if kind == 'prefix':
                value['policies'][8]['rules'] = [{'id': 'r', 'prefix': 'bad', 'action': 'permit'}]
            elif kind == 'duplicate':
                value['policies'][8]['id'] = 'p0'
            else:
                value['devices'][0]['peers'][0]['export'] = 'missing'
            with self.assertRaises(PlanError):
                validate(value, {'R1'})

    def test_wrong_decisions_remain_and_parent_is_immutable(self):
        before = deepcopy(self.source)
        out = apply(self.source, {'version': VERSION, 'actions': [
            {'op': 'set_asn', 'device_id': 'R1', 'asn': 42},
            {'op': 'set_peer_policy', 'device_id': 'R1', 'peer_id': 'R2', 'direction': 'export',
             'policy': {'rules': [{'prefix': '192.0.2.0/24', 'action': 'deny'}], 'default': 'permit'}}]})
        self.assertEqual(out['devices'][0]['asn'], 42)
        policy = next(p for p in out['policies'] if p['id'] == out['devices'][0]['peers'][0]['export'])
        self.assertEqual(policy['rules'][0]['action'], 'deny')
        self.assertEqual(self.source, before)
