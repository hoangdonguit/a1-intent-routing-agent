import json
import unittest
from copy import deepcopy
from a1_intent_routing import dev_hybrid as c


class DevHybridTest(unittest.TestCase):
    def setUp(self):
        self.plan = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R1', 'asn': 65001, 'originate': ['192.168.1.0/24'], 'peers': []}]}
        self.base = {'R1': 'hostname R1\ninterface eth1\n ip address 192.168.1.1/24\nexit\n'}

    def test_no_peer_or_origin_is_inferred_and_base_is_preserved(self):
        before = deepcopy(self.plan)
        plan, configs = c.materialize(self.plan, {'R1'}, self.base)
        self.assertEqual(plan, before)
        self.assertEqual(plan['devices'][0]['peers'], [])
        self.assertIn('ip address 192.168.1.1/24', configs['R1'])
        self.assertEqual(self.plan, before)

    def test_edit_does_not_correct_bad_network_choice(self):
        wire = {'kind': 'edits', 'edits': {'version': 'bgp-inline-policy-actions-v4',
                'actions': [{'op': 'set_asn', 'device_id': 'R1', 'asn': 64599}]}}
        plan, configs = c.materialize(wire, {'R1'}, self.base, self.plan, True)
        self.assertEqual(plan['devices'][0]['asn'], 64599)
        self.assertIn('router bgp 64599', configs['R1'])

    def test_a1_has_only_literal_fail_and_same_options(self):
        initial = {'messages': [{'role': 'system', 'content': 'fixed'}], 'options': c.OPTIONS}
        result = {'status': 'fail', 'errors': [{'expected': 'SECRET', 'observed': 'bad'}]}
        request = c.repair_payload(initial, 'A1', 'own-output', result, self.plan, None, True)
        self.assertEqual(request['messages'][-1], {'role': 'user', 'content': 'FAIL'})
        self.assertNotIn('SECRET', json.dumps(request))
        self.assertEqual(request['options'], c.OPTIONS)
        self.assertEqual(initial['messages'], [{'role': 'system', 'content': 'fixed'}])

    def test_b1_never_receives_feedback(self):
        with self.assertRaises(ValueError):
            c.feedback('B1', {'status': 'fail'})

    def test_cycle_budget_environment_and_coverage_stops(self):
        self.assertEqual(c.continuation('B1', 0, {'status': 'fail'}, False), 'one_pass_complete')
        self.assertEqual(c.continuation('A2', 1, {'status': 'fail'}, True), 'stagnated')
        self.assertEqual(c.continuation('A2', 5, {'status': 'fail'}, False), 'budget_exhausted')
        self.assertEqual(c.continuation('A2', 0, {'status': 'environment_error'}, False), 'tool_environment')
        self.assertIsNone(c.continuation('A2', 0, {'status': 'environment_error', 'repairable_coverage': True}, False))
        self.assertEqual(c.continuation('A2', 1, {'status': 'pass'}, False), 'repaired_pass')

    def test_initial_schema_and_repair_envelope_are_distinct(self):
        from jsonschema import Draft202012Validator
        Draft202012Validator(c.schema({'R1'})).validate(self.plan)
        Draft202012Validator(c.schema({'R1'}, True)).validate({'kind': 'plan', 'plan': self.plan})
        with self.assertRaises(ValueError):
            c.materialize({'kind': 'edits', 'edits': {'version': 'bgp-inline-policy-actions-v4', 'actions': []}},
                          {'R1'}, self.base, None, True)
