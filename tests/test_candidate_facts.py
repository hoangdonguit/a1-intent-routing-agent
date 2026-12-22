import unittest
from copy import deepcopy
from a1_intent_routing.candidate_facts import routing_facts


class CandidateFactsTest(unittest.TestCase):
    def test_factual_static_and_policy_without_route_solution(self):
        topology={'nodes':[{'name':'R1','interfaces':[{'ipv4':'10.0.12.1/30'}]}]}
        configs={'R1':'ip route 192.168.2.0/24 10.0.23.1\nip route 10.0.23.0/30 10.0.12.2\nip route 192.168.4.0/24 eth1\nip prefix-list BLOCK seq 10 permit 192.168.2.0/24\nroute-map SEND deny 10\n match ip address prefix-list BLOCK\n neighbor 10.0.12.2 route-map SEND out\n network 192.168.2.0/24\n'}
        before=deepcopy((configs,topology));facts=routing_facts(configs,topology)
        row=facts['devices']['R1'];self.assertEqual([False,True],[x['next_hop_on_public_connected_subnet'] for x in row['static_next_hops']])
        self.assertEqual(4,len(row['policy_statements']));self.assertEqual(1,len(row['network_statements']))
        self.assertEqual(before,(configs,topology));self.assertNotIn('status',facts)
        self.assertIn('recursive',facts['caution'])

    def test_local_address_does_not_become_valid_next_hop(self):
        facts=routing_facts({'R1':'ip route 192.168.1.0/24 10.0.12.1'}, {'nodes':[{'name':'R1','interfaces':[{'ipv4':'10.0.12.1/30'}]}]})
        self.assertTrue(facts['devices']['R1']['static_next_hops'][0]['next_hop_is_local_address'])
