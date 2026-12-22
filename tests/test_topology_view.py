"""Physical facts and paired payload isolation, no live model or lab."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from a1_intent_routing.topology_view import router_endpoint_view
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import topology_repair_pilot as pilot

class TopologyViewTests(unittest.TestCase):
    def topology(self):
        return {'topology_id':'fixture','nodes':[
            {'name':'A','kind':'router','interfaces':[{'name':'p1','ipv4':'192.0.2.1/30'},{'name':'p2','ipv4':'198.51.100.1/24'}]},
            {'name':'B','kind':'router','interfaces':[{'name':'p9','ipv4':'192.0.2.2/30'}]},
            {'name':'H','kind':'host','interfaces':[{'name':'eth0','ipv4':'198.51.100.10/24'}],'gateway':'198.51.100.1'}],
            'links':[{'a':{'node':'A','interface':'p1'},'b':{'node':'B','interface':'p9'}},
                     {'a':{'node':'A','interface':'p2'},'b':{'node':'H','interface':'eth0'}}]}
    def test_both_directions_and_host_facts_preserved_without_mutation(self):
        source=self.topology();before=deepcopy(source);result=router_endpoint_view(source)
        self.assertEqual(source,before);self.assertEqual(result['nodes'],source['nodes'])
        a,b=result['physical_links_by_router']['A'],result['physical_links_by_router']['B']
        self.assertEqual(a[0],{'local_interface':'p1','local_ipv4':'192.0.2.1/30','remote_node':'B','remote_interface':'p9','remote_ipv4':'192.0.2.2/30'})
        self.assertEqual(b[0]['remote_ipv4'],'192.0.2.1/30')
        self.assertEqual(a[1]['remote_node'],'H');self.assertEqual(a[1]['remote_ipv4'],'198.51.100.10/24')
        self.assertEqual(set(result),{'topology_id','nodes','physical_links_by_router'})
    def test_unrepresentable_edge_is_rejected_instead_of_silently_dropped(self):
        t=self.topology();t['nodes'][0]['kind']='host';t['nodes'][1]['kind']='host'
        with self.assertRaises(ValueError):router_endpoint_view(t)
    def test_payload_only_topology_changes_and_feedback_source_options_exact(self):
        payload={'messages':[{'role':'system','content':'v2'},
            {'role':'user','content':json.dumps({'topology':self.topology(),'specification':{'keep':'exact'},'base_configs':{'A':'exact'}})},
            {'role':'assistant','content':'frozen source'}, {'role':'user','content':'frozen A2 feedback'}],
            'options':{'num_ctx':8192,'num_predict':2048}}
        branch={'payload':payload,'label':'old','feedback_method':'A2'}
        class Guard:
            def measure(self,p):return {'within_budget':True}
        with patch.object(pilot,'make_pair',return_value=[None,deepcopy(branch)]),patch.object(pilot,'read',return_value=payload):
            c,t=pilot.branches(Guard())
        self.assertEqual(c['payload'],payload)
        changed=deepcopy(t['payload']);changed['messages'][1]=payload['messages'][1]
        self.assertEqual(changed,payload)
        cp,tp=[json.loads(x['payload']['messages'][1]['content']) for x in (c,t)]
        tp['topology']=cp['topology'];self.assertEqual(cp,tp)

    def test_peer_addresses_are_remote_and_host_never_becomes_peer(self):
        from a1_intent_routing.topology_view import bgp_peer_view
        topology=self.topology(); before=deepcopy(topology)
        result=bgp_peer_view(topology,{'A':64501,'B':64502})
        self.assertEqual(result['inter_as_physical_peers'],{
            'A':[{'remote_node':'B','neighbor_address':'192.0.2.2','remote_as':64502}],
            'B':[{'remote_node':'A','neighbor_address':'192.0.2.1','remote_as':64501}]})
        self.assertEqual(topology,before)
        self.assertNotIn('routes',result)

    def test_same_as_link_is_not_labeled_inter_as_and_missing_asn_rejected(self):
        from a1_intent_routing.topology_view import bgp_peer_view
        self.assertEqual(bgp_peer_view(self.topology(),{'A':64501,'B':64501})['inter_as_physical_peers'],{'A':[],'B':[]})
        with self.assertRaises(ValueError):bgp_peer_view(self.topology(),{'A':64501})

    def test_host_lans_are_physical_facts_not_routes_or_intent_policy(self):
        from a1_intent_routing.topology_view import bgp_host_lan_view
        topology=self.topology();before=deepcopy(topology)
        view=bgp_host_lan_view(topology,{'A':64501,'B':64502})
        self.assertEqual(view['directly_connected_host_lans'],{'A':[{'host':'H','network':'198.51.100.0/24','local_interface':'p2'}],'B':[]})
        self.assertEqual(topology,before)
        topology['nodes'][2]['interfaces'][0]['ipv4']='203.0.113.10/24'
        with self.assertRaises(ValueError):bgp_host_lan_view(topology,{'A':64501,'B':64502})
