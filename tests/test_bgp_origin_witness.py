from copy import deepcopy
from ipaddress import IPv4Interface
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
from bgp_plan_controls import positive
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_origin_witness import build_witness


class OriginWitnessTest(unittest.TestCase):
    def setUp(self):
        public, self.t, _, _ = load_case(ROOT, 'dev_ebgp_prefix_01')
        self.plan = positive(public, self.t)
        next(d for d in self.plan['devices'] if d['id'] == 'R2')['originate'].append('192.168.2.0/24')
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        p = Path(self.tmp.name) / 'route.json'; p.write_text('{}')
        gap = {'device': 'R2', 'prefix': '192.168.2.0/24', 'statement': 'network 192.168.2.0/24',
               'public_connected_prefixes': [str(IPv4Interface(i.ipv4).network) for n in self.t.nodes if n.name == 'R2' for i in n.interfaces]}
        self.result = {'status': 'environment_error', 'reports': [{'tool': t, 'status': 'pass'} for t in
            ('syntax_checker', 'protocol_scope', 'lab_ping_tester', 'bgp_export_tester')] + [
            {'tool': 'batfish_verifier', 'status': 'environment_error',
             'unsupported': ['Transit/nonconnected network origination: known'],
             'errors': [{'status': 'environment_error', 'property': 'bgp_origination_coverage', 'observed': [gap]}]}]}
        self.result['reports'][2]['checks'] = [{'device': 'R2', 'property': 'prefix:192.168.2.0/24',
            'status': 'pass', 'evidence': [str(p)], 'observed': [{'protocol': 'bgp', 'selected': True,
            'installed': True, 'nexthops': [{'ip': '10.6.2.2', 'active': True, 'fib': True}]}]}]

    def test_native_witness_does_not_modify_or_recommend_literal_removal(self):
        old = deepcopy(self.plan)
        body = build_witness(self.plan, self.t, self.result)
        self.assertEqual(body['native_alternate_origin_witnesses'][0]['other_declared_connected_origins'], ['R4'])
        self.assertEqual(self.plan, old)
        self.assertNotIn('Remove network', str(body))

    def test_no_alternate_origin_or_nonlearned_route_is_rejected(self):
        for kind in ('origin', 'route'):
            plan, result = deepcopy(self.plan), deepcopy(self.result)
            if kind == 'origin':
                next(d for d in plan['devices'] if d['id'] == 'R4')['originate'] = []
            else:
                result['reports'][2]['checks'][0]['observed'][0]['nexthops'][0]['ip'] = '0.0.0.0'
            with self.assertRaises(ValueError):
                build_witness(plan, self.t, result)
