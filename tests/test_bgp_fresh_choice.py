import json
import unittest
from copy import deepcopy
from pathlib import Path
from jsonschema.exceptions import ValidationError
from a1_intent_routing import bgp_fresh_choice as contract
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_obligations import check

ROOT = Path(__file__).resolve().parents[1]


class FreshChoiceTest(unittest.TestCase):
    def setUp(self):
        self.public, self.topology, self.base, _ = load_case(ROOT, 'dev_ebgp_prefix_02')
        # Verifier fixture only. The request builder never reads this fixture.
        self.wire = json.loads((ROOT / 'tests/fixtures/bgp-obligations-parent.json').read_text())
        self.wire['version'] = contract.VERSION
        for node in self.wire['devices']:
            node.pop('originate')
        self.wire['source_router_for_host_lan'] = {'H1': 'R1', 'H2': 'R4', 'H3': 'R6'}
        self.prefixes = {'H1': '192.168.1.0/24', 'H2': '192.168.2.0/24', 'H3': '192.168.3.0/24'}

    def lower(self, wire=None):
        return contract.materialize(wire or self.wire, self.prefixes, self.base)

    def test_wrong_source_not_relocated(self):
        self.wire['source_router_for_host_lan']['H2'] = 'R2'
        plan, _ = self.lower()
        nodes = {n['id']: n for n in plan['devices']}
        self.assertEqual(nodes['R2']['originate'], [self.prefixes['H2']])
        self.assertEqual(nodes['R4']['originate'], [])
        self.assertFalse(check(plan, self.public, self.topology, self.base)['offline_ready'])

    def test_empty_peer_list_not_completed(self):
        self.wire['devices'][0]['peers'] = []
        plan, _ = self.lower()
        self.assertEqual(plan['devices'][0]['peers'], [])

    def test_wrong_asn_and_activation_not_corrected(self):
        self.wire['devices'][0]['asn'] = 12345
        self.wire['devices'][0]['peers'][0]['ipv4'] = False
        plan, configs = self.lower()
        self.assertEqual(plan['devices'][0]['asn'], 12345)
        self.assertFalse(plan['devices'][0]['peers'][0]['ipv4'])
        self.assertIn('router bgp 12345', configs[plan['devices'][0]['id']])

    def test_missing_source_rejected_and_input_unchanged(self):
        del self.wire['source_router_for_host_lan']['H2']
        before = deepcopy(self.wire)
        with self.assertRaises(ValidationError):
            self.lower()
        self.assertEqual(self.wire, before)

    def test_interface_base_preserved(self):
        _, configs = self.lower()
        for node, text in self.base.items():
            for line in text.splitlines():
                if line.strip().startswith(('interface ', 'ip address ')):
                    self.assertIn(line.strip(), configs[node])

    def test_A1_feedback_is_literal_and_schema_unchanged(self):
        initial = {'messages': [{'role': 'user', 'content': 'public'}],
                   'format': contract.schema(self.base, self.prefixes), 'options': {'seed': 539}}
        a1 = contract.repair_payload(initial, 'A1', 'own output', 'secret detailed error')
        a2 = contract.repair_payload(initial, 'A2', 'own output', 'actual structured error')
        self.assertEqual(a1['messages'][-1]['content'], 'FAIL')
        self.assertEqual(a1['format'], a2['format'])
        self.assertEqual(a1['options'], a2['options'])
        self.assertEqual(len(initial['messages']), 1)
        with self.assertRaises(ValueError):
            contract.repair_payload(initial, 'B1', '', '')

    def test_ordered_rules_and_unattached_policy_not_repaired(self):
        self.wire['policies'] = [
            {'id': 'allow', 'rules': [], 'default': 'permit'},
            {'id': 'filter', 'rules': [
                {'id': 'first', 'prefix': '192.168.2.0/24', 'action': 'permit'},
                {'id': 'second', 'prefix': '192.168.2.0/24', 'action': 'deny'},
            ], 'default': 'permit'},
        ]
        for node in self.wire['devices']:
            for peer in node['peers']:
                peer['import'] = peer['export'] = 'allow'
        plan, _ = self.lower()
        self.assertEqual(plan['policies'][1]['rules'], self.wire['policies'][1]['rules'])
        self.assertFalse(check(plan, self.public, self.topology, self.base)['offline_ready'])
        # Positive control on verifier side: activate an actual deny policy.
        self.wire['policies'][1]['rules'] = [self.wire['policies'][1]['rules'][1]]
        for node in self.wire['devices']:
            for peer in node['peers']:
                peer['export'] = 'filter'
        plan, _ = self.lower()
        self.assertTrue(check(plan, self.public, self.topology, self.base)['offline_ready'])
