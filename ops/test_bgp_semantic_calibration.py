import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('bgp_semantics',Path(__file__).with_name('run_bgp_semantic_calibration.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class SemanticCounterfactualTest(unittest.TestCase):
    def test_removes_only_literal_nonconnected_networks_and_preserves_other_bytes(self):
        node={'interfaces':[{'ipv4':'192.0.2.1/24'}]};text='router bgp 1\n address-family ipv4 unicast\n  network 192.0.2.0/24\n  network 198.51.100.0/24\n exit-address-family\n'
        result,changes=m.remove_nonconnected_networks(text,node)
        self.assertEqual(text.replace('  network 198.51.100.0/24\n',''),result);self.assertEqual(1,len(changes));self.assertEqual(4,changes[0]['line'])
        self.assertEqual((result,[]),m.remove_nonconnected_networks(result,node))

if __name__=='__main__':unittest.main()
