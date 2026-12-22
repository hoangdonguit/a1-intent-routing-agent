import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'scripts'), str(ROOT / 'src')]
import ext_common as ec  # noqa: E402
import split_extension as se  # noqa: E402


def result(status, checks):
    return {'status': status, 'reports': [{'tool': t, 'checks': cs} for t, cs in checks.items()], 'errors': []}


class ExtCommonTest(unittest.TestCase):
    def test_ecmp_v2_only_with_batfish_path_fail(self):
        ecmp = {'property': 'intent.ecmp', 'observed': 'multipath detected', 'status': 'environment_error'}
        bf_fail = {'property': 'traffic:0:path', 'status': 'fail'}
        bf_pass = {'property': 'traffic:0:path', 'status': 'pass'}
        self.assertEqual(ec.ecmp_v2(result('environment_error', {'lab_ping_tester': [ecmp], 'batfish_verifier': [bf_fail]}))['status'], 'fail')
        self.assertEqual(ec.ecmp_v2(result('environment_error', {'lab_ping_tester': [ecmp], 'batfish_verifier': [bf_pass]}))['status'], 'environment_error')
        other = {'property': 'convergence', 'observed': 'timeout', 'status': 'environment_error'}
        self.assertEqual(ec.ecmp_v2(result('environment_error', {'lab_ping_tester': [ecmp, other], 'batfish_verifier': [bf_fail]}))['status'], 'environment_error')
        iso = result('environment_error', {'syntax_checker': []})
        iso['errors'] = [{'property': 'evaluator_environment'}]
        self.assertEqual(ec.ecmp_v2(iso)['status'], 'environment_error')

    def test_redirect_only_manifest(self):
        ec.write_merged()
        rr = ec.RedirectRoot(ec.ROOT)
        self.assertEqual(rr / 'data/benchmark/manifest.json', ec.MERGED)
        self.assertEqual(rr / 'labs', ec.ROOT / 'labs')
        merged = json.loads(ec.MERGED.read_text())
        base = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())
        self.assertEqual(merged['entries'][:len(base['entries'])], base['entries'])

    def test_split_deterministic_and_disjoint(self):
        a, b = se.split(), se.split()
        self.assertEqual(a, b)
        self.assertEqual(json.loads(se.OUT.read_text()), json.loads(json.dumps(a)))
        for g in a['groups'].values():
            self.assertFalse(set(g['ext_dev']) & set(g['ext_holdout']))
            self.assertEqual(len(g['ext_dev']), 4)


if __name__ == '__main__':
    unittest.main()
