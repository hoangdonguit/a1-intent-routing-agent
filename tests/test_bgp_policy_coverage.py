"""Coverage guard must preserve uncertainty, including valid inherited policy."""
import tempfile
from pathlib import Path
import unittest
from a1_intent_routing.batfish import bgp_policy_coverage, implicit_policy_projection


class PolicyCoverageTests(unittest.TestCase):
    def inspect(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'R1.conf'
            path.write_text(text)
            return bgp_policy_coverage({'R1': path})

    def test_established_peer_without_policy_is_not_assumed_supported(self):
        self.assertEqual(self.inspect('neighbor 192.0.2.2 remote-as 64513\n')[0]['unmodeled_directions'], ['in', 'out'])

    def test_one_direction_still_needs_calibration(self):
        self.assertEqual(self.inspect('neighbor 192.0.2.2 remote-as 64513\nneighbor 192.0.2.2 route-map ACCEPT in\n')[0]['unmodeled_directions'], ['out'])

    def test_explicit_maps_supported_without_rewriting_candidate(self):
        self.assertEqual(self.inspect('neighbor 192.0.2.2 remote-as 64513\nneighbor 192.0.2.2 route-map IN in\nneighbor 192.0.2.2 route-map OUT out\n'), [])

    def test_peer_group_inheritance_is_uncalibrated_not_a_config_failure(self):
        self.assertTrue(self.inspect('neighbor GROUP remote-as external\nneighbor GROUP route-map IN in\nneighbor 192.0.2.2 remote-as 64513\nneighbor 192.0.2.2 peer-group GROUP\n'))

    def test_no_bgp_is_not_a_policy_gap(self):
        self.assertEqual(self.inspect('ip route 203.0.113.0/24 192.0.2.2\n'), [])

    def test_directional_default_deny_and_original_unchanged(self):
        text = 'router bgp 64512\n neighbor 192.0.2.2 remote-as 64513\n neighbor 192.0.2.2 route-map ALLOW out\n'
        extra, plan = implicit_policy_projection(text)
        self.assertEqual(plan['implicit_deny'], [{'peer': '192.0.2.2', 'direction': 'in'}])
        self.assertIn('route-map A1_FRR_IMPLICIT_DENY deny 10', extra)
        self.assertNotIn('A1_FRR_IMPLICIT_DENY', text)

    def test_ibgp_does_not_inherit_ebgp_default_deny(self):
        extra, plan = implicit_policy_projection('router bgp 64512\nneighbor 192.0.2.2 remote-as 64512\n')
        self.assertEqual(extra, '')
        self.assertTrue(plan['supported'])

    def test_uncalibrated_modes_and_policy_retraction_stay_unsupported(self):
        base = 'router bgp 64512\n neighbor 192.0.2.2 remote-as 64513\n'
        for line in ('no bgp ebgp-requires-policy', 'frr defaults datacenter',
                     'neighbor GROUP peer-group', 'neighbor 192.0.2.2 prefix-list FILTER in',
                     'no neighbor 192.0.2.2 route-map OLD in', 'address-family ipv6 unicast'):
            with self.subTest(line=line):
                extra, plan = implicit_policy_projection(base+line+'\n')
                self.assertEqual(extra, '')
                self.assertFalse(plan['supported'])

    def test_reserved_identifier_collision_is_never_overwritten(self):
        extra, plan = implicit_policy_projection('router bgp 64512\nroute-map A1_FRR_IMPLICIT_DENY permit 10\n')
        self.assertEqual(extra, '')
        self.assertFalse(plan['supported'])
