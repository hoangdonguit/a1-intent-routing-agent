"""Candidate-local hints grounded in the real FRR exit-address-family failure."""
from pathlib import Path
import subprocess
import sys
import unittest
from a1_intent_routing.frr_diagnostics import observation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from probe_bgp_context_order import counterfactual

class ContextHintTests(unittest.TestCase):
    def text(self):
        return 'router bgp 64501\n address-family ipv4 unicast\n  network 198.51.100.0/24\n  neighbor 192.0.2.2 remote-as 64502\n  neighbor 192.0.2.2 activate\n exit-address-family\nexit\n'
    def test_rejected_closing_line_reports_earlier_peer_declaration(self):
        result=subprocess.CompletedProcess([],2,'','line 6: % Unknown command[28]: exit-address-family\n')
        d=observation(result,self.text(),None)['diagnostics']
        self.assertEqual(d['rejected_statements'][0]['line'],6)
        hint=d['bgp_context_hint']
        self.assertEqual(hint['address_family_line'],2)
        self.assertEqual(hint['remote_as_after_address_family'],[{'line':4,'statement':'neighbor 192.0.2.2 remote-as 64502'}])
    def test_no_hint_without_supporting_candidate_statement(self):
        result=subprocess.CompletedProcess([],2,'','line 6: % Unknown command[28]: exit-address-family\n')
        self.assertNotIn('bgp_context_hint',observation(result,self.text().replace('  neighbor 192.0.2.2 remote-as 64502\n',''),None)['diagnostics'])
    def test_counterfactual_moves_only_same_remote_as_before_af(self):
        source=self.text();derived,moved=counterfactual(source)
        self.assertEqual(moved,[3])
        self.assertEqual(sorted(x.strip() for x in source.splitlines()),sorted(x.strip() for x in derived.splitlines()))
        self.assertLess(derived.index('neighbor 192.0.2.2 remote-as'),derived.index('address-family ipv4 unicast'))
        with self.assertRaises(ValueError):counterfactual(derived)
