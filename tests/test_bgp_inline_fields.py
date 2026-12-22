from copy import deepcopy
import unittest
from a1_intent_routing.bgp_inline_fields import apply, VERSION
from a1_intent_routing.bgp_plan import PlanError


class AddressEditTest(unittest.TestCase):
    def setUp(self):
        self.parent = {'version': 'bgp-plan-v1', 'policies': [], 'devices': [
            {'id': 'R5', 'asn': 65005, 'originate': [], 'peers': [
                {'id': 'R2', 'address': '10.6.2.1', 'remote_as': 65002, 'ipv4': True, 'import': 'none', 'export': 'none'}]}]}

    def wire(self, address, peer='R2'):
        return {'version': VERSION, 'actions': [{'op': 'set_peer_address', 'device_id': 'R5', 'peer_id': peer, 'address': address}]}

    def test_only_model_chosen_address_changes_even_if_wrong(self):
        old = deepcopy(self.parent)
        result = apply(self.parent, self.wire('198.18.0.1'))
        expected = deepcopy(old)
        expected['devices'][0]['peers'][0]['address'] = '198.18.0.1'
        self.assertEqual(result, expected)
        self.assertEqual(self.parent, old)

    def test_missing_peer_and_invalid_ip_are_rejected_not_filled(self):
        for wire in (self.wire('10.6.7.1', 'missing'), self.wire('bad\nrouter bgp 1')):
            with self.assertRaises(PlanError):
                apply(self.parent, wire)
