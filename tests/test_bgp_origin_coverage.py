from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from a1_intent_routing.bgp_origin_coverage import origination_gaps

class OriginCoverageTest(unittest.TestCase):
    def test_connected_transit_and_alternate_forms_are_distinct(self):
        node=SimpleNamespace(name='R2',kind='router',interfaces=[SimpleNamespace(ipv4='192.0.2.1/24')]);topology=SimpleNamespace(nodes=[node])
        with TemporaryDirectory() as d:
            p=Path(d)/'R2.conf';p.write_text('router bgp 64512\n address-family ipv4 unicast\n  network 192.0.2.0/24\nexit-address-family\n')
            self.assertEqual([],origination_gaps(topology,{'R2':p}))
            p.write_text(p.read_text()+'network 198.51.100.0/24\n');before=p.read_bytes();gaps=origination_gaps(topology,{'R2':p})
            self.assertEqual('198.51.100.0/24',gaps[0]['prefix']);self.assertEqual(before,p.read_bytes())
            p.write_text('network 192.0.2.0/24 route-map CUSTOM\n')
            self.assertIn('outside calibrated',origination_gaps(topology,{'R2':p})[0]['reason'])

    def test_no_network_statement_never_invents_one(self):
        topology=SimpleNamespace(nodes=[SimpleNamespace(name='R1',kind='router',interfaces=[])])
        with TemporaryDirectory() as d:
            p=Path(d)/'R1.conf';p.write_text('router bgp 1\n')
            self.assertEqual([],origination_gaps(topology,{'R1':p}))

if __name__=='__main__':unittest.main()
