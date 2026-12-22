import unittest
from a1_intent_routing.bgp_policy_trace import export_witnesses

class PolicyWitnessTest(unittest.TestCase):
    def test_prefix_list_deny_does_not_match_route_map_deny(self):
        text='ip prefix-list BLOCK seq 10 deny 198.51.100.0/24\nroute-map SEND deny 10\n match ip address prefix-list BLOCK\nexit\nroute-map SEND permit 20\nexit\nneighbor 192.0.2.2 route-map SEND out\n'
        result=export_witnesses(text,['198.51.100.0/24'])[0]
        self.assertEqual('permit',result['candidate_export_decision'])
        corrected=text.replace('BLOCK seq 10 deny','BLOCK seq 10 permit')
        self.assertEqual('deny',export_witnesses(corrected,['198.51.100.0/24'])[0]['candidate_export_decision'])

    def test_sequence_length_range_and_default_deny(self):
        text='ip prefix-list EXPORT seq 20 permit 0.0.0.0/0 le 32\nip prefix-list EXPORT seq 10 deny 198.51.100.0/24\nroute-map SEND permit 10\n match ip address prefix-list EXPORT\nexit\nneighbor 192.0.2.2 route-map SEND out\n'
        result=export_witnesses(text,['198.51.100.0/24','198.51.100.0/25'])
        self.assertEqual(['deny','permit'],[x['candidate_export_decision'] for x in result])

    def test_advanced_policy_is_unavailable_not_permit(self):
        text='route-map SEND permit 10\n on-match next\nexit\nneighbor 192.0.2.2 route-map SEND out\n'
        result=export_witnesses(text,['203.0.113.0/24'])[0]
        self.assertIsNone(result['candidate_export_decision']);self.assertIsNotNone(result['unavailable'])

if __name__=='__main__':unittest.main()
