import importlib.util
from copy import deepcopy
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('compact_probe',Path(__file__).with_name('run_bgp_compact_probe.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PublicProjectionTest(unittest.TestCase):
    def test_public_projection_keeps_physical_facts_and_ignores_evaluator_fields(self):
        topology={'nodes':[{'name':'R1','kind':'router'},{'name':'H1','kind':'host','interfaces':[{'name':'eth0','ipv4':'192.0.2.10/24'}]}],
            'physical_links_by_router':{'R1':[{'local_interface':'eth1','local_ipv4':'192.0.2.1/24','remote_node':'H1','remote_interface':'eth0','remote_ipv4':'192.0.2.10/24'}]},
            'inter_as_physical_peers':{'R1':[]},'directly_connected_host_lans':{'R1':[{'host':'H1','network':'192.0.2.0/24','local_interface':'eth1'}]}}
        body={'case_id':'dev_fixture','task_group':'ebgp_prefix','intent':'Keep the public host','topology':topology,'fixed_asns':{'R1':65001},'base_configs':{'R1':'hostname R1\n'},'oracle':{'answer':'must not copy'},'prefix_checks':[{'secret':True}]}
        before=deepcopy(body);projected=m.compact_public(body)
        self.assertNotIn('oracle',projected);self.assertNotIn('prefix_checks',projected)
        endpoints=projected['routers']['R1']['physical_connections'];self.assertEqual('192.0.2.10/24',endpoints[0]['remote_ipv4'])
        self.assertEqual(body['topology']['nodes'][1],projected['hosts']['H1']);self.assertEqual(before,body)

if __name__=='__main__':unittest.main()
