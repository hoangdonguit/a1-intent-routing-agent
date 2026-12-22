from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
from bgp_plan_controls import positive
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_import_witness import build


class ImportWitnessTest(unittest.TestCase):
    def setUp(self):
        self.public, self.topology, _, _ = load_case(ROOT, 'dev_ebgp_prefix_01')
        self.plan = positive(self.public, self.topology)
        self.plan['policies'].append({'id': 'block', 'rules': [], 'default': 'deny'})
        for d in self.plan['devices']:
            if d['id'] in ('R1', 'R5'):
                next(p for p in d['peers'] if p['address'] in ('10.6.6.1', '10.6.5.2'))['import'] = 'block'
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = Path(self.tmp.name) / 'rib.json'; p.write_text('{}')
        failures = [{'device': n, 'property': 'prefix:192.168.3.0/24', 'status': 'fail',
                     'expected': {'present': True}, 'observed': [], 'evidence': [str(p)]} for n in ('R1', 'R5')]
        convergence = {'device': None, 'property': 'convergence', 'status': 'fail', 'observed': {'stable_kernel_fib': True, 'neighbors': {
            'R1': {'peers': {'10.6.6.1': {'state': 'Established'}}},
            'R5': {'peers': {'10.6.5.2': {'state': 'Established'}}},
            'R6': {'peers': {'10.6.6.2': {'state': 'Established'}, '10.6.5.1': {'state': 'Established'}}}}}}
        self.result = {'status': 'environment_error', 'disagreements': [{'property_id': 'R2:prefix:192.168.2.0/24'}],
            'reports': [{'tool': t, 'status': 'pass'} for t in ('syntax_checker', 'protocol_scope', 'bgp_export_tester')] + [
            {'tool': 'lab_ping_tester', 'status': 'fail', 'checks': [convergence, *failures]},
            {'tool': 'batfish_verifier', 'status': 'environment_error', 'checks': deepcopy(failures),
             'unsupported': ['Transit/nonconnected network origination: known'],
             'errors': [{'status': 'environment_error', 'property': 'bgp_origination_coverage'}]}]}

    def test_two_qualified_imports_and_uncertainty_preserved(self):
        old = deepcopy(self.plan)
        body = build(self.plan, self.topology, self.public, self.result)
        witness = body['import_cut_witnesses'][0]
        self.assertEqual(witness['prefix'], '192.168.3.0/24')
        self.assertEqual({r['device'] for r in witness['all_direct_receiver_imports_deny']}, {'R1', 'R5'})
        self.assertIn('not advertised-routes', body['coverage'])
        self.assertEqual(body['retained_disagreement_ids'], ['R2:prefix:192.168.2.0/24'])
        self.assertEqual(self.plan, old)

    def test_outage_disputed_target_missing_evidence_or_unready_session_rejected(self):
        for kind in ('outage', 'dispute', 'missing', 'session'):
            result = deepcopy(self.result)
            if kind == 'outage':
                result['reports'][-1]['errors'][0]['property'] = 'timeout'
            elif kind == 'dispute':
                result['disagreements'].append({'property_id': 'R1:prefix:192.168.3.0/24'})
            elif kind == 'missing':
                result['reports'][-2]['checks'][1]['evidence'] = ['/missing/evidence']
            else:
                result['reports'][-2]['checks'][0]['observed']['neighbors']['R6']['peers']['10.6.6.2']['state'] = 'Active'
            with self.assertRaises(ValueError):
                build(self.plan, self.topology, self.public, result)

    def test_one_permitting_neighbor_or_blocked_sender_is_not_import_cut(self):
        for sender in (False, True):
            plan = deepcopy(self.plan)
            node = next(d for d in plan['devices'] if d['id'] == ('R6' if sender else 'R1'))
            peer = node['peers'][0] if sender else next(p for p in node['peers'] if p['address'] == '10.6.6.1')
            peer['export' if sender else 'import'] = 'block' if sender else 'accept'
            with self.assertRaises(ValueError):
                build(plan, self.topology, self.public, self.result)
