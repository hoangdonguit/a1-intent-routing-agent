import unittest
from copy import deepcopy
from a1_intent_routing.bgp_object_update import apply, schema, VERSION
from a1_intent_routing.bgp_object_controller import repair_payload, terminal, candidate_identity
from a1_intent_routing.bgp_plan import PlanError, render


class ObjectControllerTest(unittest.TestCase):
    def setUp(self):
        self.plan = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R1', 'asn': 65001, 'originate': ['192.0.2.0/24'], 'peers': []},
            {'id': 'R2', 'asn': 65002, 'originate': [], 'peers': []}]}
        self.update = {'version': VERSION, 'replacement': None,
                       'device_updates': [], 'policies': None}
        self.devices = {'R1', 'R2'}

    def test_wrong_decisions_remain_wrong_and_base_is_preserved(self):
        bad = deepcopy(self.plan['devices'][0])
        bad.update(asn=42, originate=['198.18.0.0/24'], peers=[
            {'id': 'self', 'address': '10.0.0.1', 'remote_as': 99,
             'ipv4': True, 'import': 'none', 'export': 'none'}])
        self.update['device_updates'] = [bad]
        source = deepcopy(self.plan)
        out = apply(source, self.update, self.devices)
        self.assertEqual(out['devices'][0], bad)
        self.assertEqual(out['devices'][1], source['devices'][1])
        self.assertEqual(source, self.plan)
        base = {n: 'interface eth1\n ip address 10.0.0.1/30\nexit\n' for n in self.devices}
        configs = render(out, base)
        self.assertTrue(configs['R1'].startswith(base['R1']))
        self.assertIn('router bgp 42', configs['R1'])
        self.assertIn('network 198.18.0.0/24', configs['R1'])
        self.assertNotIn('neighbor ', configs['R2'])  # missing peer never filled

    def test_atomic_policy_change_and_undefined_binding_rejected(self):
        row = deepcopy(self.plan['devices'][0])
        row['peers'] = [{'id': 'p', 'address': '10.0.0.2', 'remote_as': 65002,
                         'ipv4': True, 'import': 'none', 'export': 'out'}]
        self.update['device_updates'] = [row]
        with self.assertRaises(PlanError):
            apply(self.plan, self.update, self.devices)
        self.update['policies'] = [{'id': 'out', 'rules': [], 'default': 'permit'}]
        out = apply(self.plan, self.update, self.devices)
        self.assertEqual(out['policies'][0]['default'], 'permit')

    def test_invalid_parent_requires_full_replacement(self):
        with self.assertRaises(PlanError):
            apply(None, self.update, self.devices)
        self.update['replacement'] = self.plan
        self.assertEqual(apply(None, self.update, self.devices), self.plan)
        self.update['policies'] = []
        with self.assertRaises(PlanError):
            apply(None, self.update, self.devices)

    def test_duplicates_unknown_ids_and_injection_rejected(self):
        for rows in [[self.plan['devices'][0]] * 2,
                     [dict(self.plan['devices'][0], id='R9')],
                     [dict(self.plan['devices'][0], originate=['bad\nrouter bgp 1'])]]:
            self.update['device_updates'] = rows
            with self.assertRaises(PlanError):
                apply(self.plan, self.update, self.devices)

    def test_a1_payload_does_not_depend_on_private_error(self):
        initial = {'messages': [{'role': 'user', 'content': 'public intent'}],
                   'options': {'temperature': 0}, 'format': {}}
        turn = {'content': 'raw model JSON', 'plan': self.plan,
                'evaluation': {'status': 'fail', 'errors': []}}
        first = repair_payload(initial, [turn], 'A1', self.devices)
        turn['evaluation']['errors'] = [{'status': 'fail', 'observed': 'SECRET',
                                         'expected': 'answer', 'property': 'export'}]
        self.assertEqual(first, repair_payload(initial, [turn], 'A1', self.devices))
        a2 = repair_payload(initial, [turn], 'A2', self.devices)
        self.assertEqual(first['format'], a2['format'])
        self.assertEqual(first['options'], a2['options'])
        self.assertEqual(first['format'], schema(self.devices))
        self.assertEqual(first['messages'][-2]['content'], 'FAIL')
        self.assertIn('SECRET', str(a2['messages']))
        self.assertEqual(initial['format'], {})

    def test_short_history_and_stopping_preserve_actual_budget(self):
        history = [{'content': str(i), 'plan': self.plan,
                    'evaluation': {'status': 'fail', 'errors': []}} for i in range(5)]
        request = repair_payload({'messages': []}, history, 'A1', self.devices)
        self.assertEqual([m['content'] for m in request['messages'] if m['role'] == 'assistant'], ['3', '4'])
        self.assertEqual(terminal('B1', 0, {'status': 'fail'}, 'x', []), 'budget_exhausted')
        self.assertEqual(terminal('A2', 1, {'status': 'fail'}, 'x', ['x']), 'stagnated')
        self.assertEqual(terminal('A2', 1, {'status': 'environment_error'}, 'x', []), 'tool_environment')
        self.assertIsNone(terminal('A2', 4, {'status': 'fail'}, 'x', []))
        self.assertEqual(terminal('A2', 5, {'status': 'fail'}, 'x', []), 'budget_exhausted')
        self.assertEqual(terminal('A2', 1, {'status': 'pass'}, 'x', ['x']), 'verified_pass')
        self.assertEqual(candidate_identity(self.plan, 'first'), candidate_identity(self.plan, 'formatted'))


if __name__ == '__main__':
    unittest.main()
