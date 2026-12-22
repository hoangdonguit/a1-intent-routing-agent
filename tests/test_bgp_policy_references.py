"""Regression for FRR exit0 + undefined route-maps observed in real lab."""
from pathlib import Path
import unittest
from a1_intent_routing.frr_diagnostics import unresolved_bgp_route_maps

class PolicyReferenceTests(unittest.TestCase):
    def test_real_frr_loaded_config_exposes_missing_inbound_and_outbound(self):
        running=(Path(__file__).parent/'fixtures/frr-10.7.1/bgp-undefined-route-maps-running.txt').read_text()
        missing=unresolved_bgp_route_maps(running)
        self.assertEqual({(m['peer'],m['route_map'],m['direction']) for m in missing},
                         {('10.6.1.2','INBOUND','in'),('10.6.1.2','OUTBOUND','out'),
                          ('10.6.6.1','INBOUND','in'),('10.6.6.1','OUTBOUND','out')})

    def test_definitions_after_attachments_resolve_transient_load_warning(self):
        running='router bgp 64501\n neighbor 192.0.2.2 route-map ALLOW in\n neighbor 192.0.2.2 route-map ALLOW out\nexit\nroute-map ALLOW permit 10\nexit\n'
        self.assertEqual(unresolved_bgp_route_maps(running),[])

    def test_one_defined_direction_does_not_hide_other_missing_map(self):
        text='neighbor 192.0.2.2 route-map ALLOW in\nneighbor 192.0.2.2 route-map FILTER out\nroute-map ALLOW permit 10\n'
        self.assertEqual(unresolved_bgp_route_maps(text),[{'peer':'192.0.2.2','route_map':'FILTER','direction':'out'}])

    def test_comments_and_removed_attachments_are_not_active_references(self):
        text='! neighbor 192.0.2.2 route-map MISSING in\nno neighbor 192.0.2.2 route-map OLD out\nip prefix-list SOME permit 0.0.0.0/0 le 32\n'
        self.assertEqual(unresolved_bgp_route_maps(text),[])
