import importlib.util
from pathlib import Path
import unittest
import sys
import tempfile
import json
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/'scripts'/f'{name}.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class ReportTests(unittest.TestCase):
    def test_recovery_failed_preflight_is_recorded_as_zero_completed(self):
        report = module('recover_structured_candidates')
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            plan = base/'plan.json'
            plan.write_text(json.dumps({'inputs': [{} for _ in range(76)],
                'adapter_version': report.ADAPTER_VERSION, 'index_sha256': 'fixed',
                'protected_sha256': {}, 'code_sha256': {}, 'scope': 'fixture',
                'version': 'fixture', 'remaining_repairs_not_generated': 195}))
            with patch.object(report, 'sha', return_value='fixed'), patch.object(report, 'require_batfish', side_effect=RuntimeError('stopped')):
                with self.assertRaisesRegex(RuntimeError, 'stopped'):
                    report.execute(plan, base/'out')
            summary = json.loads((base/'out/summary.json').read_text())
            self.assertFalse(summary['complete'])
            self.assertEqual(summary['completed'], 0)
            self.assertEqual(summary['records'], [])
            self.assertIn('stopped', summary['first_error'])

    def test_recovery_input_drift_stops_before_tools_or_output(self):
        report = module('recover_structured_candidates')
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            plan = base/'plan.json'
            plan.write_text(json.dumps({'inputs': [{} for _ in range(76)],
                'adapter_version': report.ADAPTER_VERSION,
                'protected_sha256': {'changed-candidate.conf': 'expected'}, 'code_sha256': {}}))
            with patch.object(report, 'sha', return_value='changed'), patch.object(report, 'require_batfish') as tool:
                with self.assertRaisesRegex(AssertionError, 'drift'):
                    report.execute(plan, base/'out')
                tool.assert_not_called()
                self.assertFalse((base/'out').exists())

    def test_report_case_lookup_respects_dev_split(self):
        report = module('report_acceptance_metrics')
        path = report.public_case_path(ROOT, 'dev_static_01', 'dev')
        self.assertEqual(path.parent.name, 'dev_static_01')
        self.assertTrue(path.is_file())
        with self.assertRaises(ValueError):
            report.public_case_path(ROOT, 'dev_static_01', 'evaluation')

    def test_replay_prefix_pair_keeps_real_disagreement(self):
        from replay_bgp_calibration import canonical_prefix_ids
        from a1_intent_routing.evaluation import combine
        evidence = ['saved.json']
        lab = {'tool': 'lab_ping_tester', 'status': 'fail', 'checks': [dict(device='R1', property='prefix:192.0.2.0/24', property_id='R1:prefix:192.0.2.0/24', status='fail', evidence=evidence)]}
        bf = {'tool': 'batfish_verifier', 'status': 'pass', 'checks': [dict(device='R1', property='prefix:192.0.2.0/24', status='pass', evidence=evidence)]}
        syntax = {'tool': 'syntax_checker', 'status': 'pass', 'checks': [dict(property='syntax', status='pass', evidence=evidence)]}
        result = combine([syntax, lab, canonical_prefix_ids(bf)])
        self.assertEqual(result['status'], 'environment_error')
        self.assertEqual(len(result['disagreements']), 1)
        self.assertEqual(result['disagreements'][0]['property_id'], 'R1:prefix:192.0.2.0/24')

    def test_environment_repeat_kept_in_fixed_denominator_cluster(self):
        rows = [dict(case_id='c', task_group='static', method=m, repeat=n, status=('pass' if m == 'B1' else 'environment_error')) for m in ('A1', 'B1') for n in range(3)]
        result = module('report_primary_pairs').compare(rows, 'A1', 'B1', samples=100)
        self.assertEqual(result['mean_difference'], -1)
        self.assertEqual(result['paired_trials'], 3)
        self.assertEqual(result['status_by_method']['A1']['environment_error'], 3)

    def test_missing_repeat_and_duplicate_rejected(self):
        report = module('report_primary_pairs')
        row = dict(case_id='c', task_group='static', method='A1', repeat=0, status='pass')
        for rows in ([row], [row, row]):
            with self.assertRaises(ValueError):
                report.compare(rows, 'A1', 'B1', samples=10)

    def test_ping_alone_is_not_path_regression_preservation(self):
        report = module('report_acceptance_metrics')
        check = dict(tool='lab_ping_tester', property='regression.reachability', status='pass', evidence=['real.json'])
        record = {'evaluation': {'checks': [check]}}
        self.assertEqual(report.regression(record, 1), 'unavailable')
        record['evaluation']['checks'].append(dict(check, property='regression.path'))
        self.assertEqual(report.regression(record, 1), 'preserved_lab')
        record['evaluation']['checks'][1]['status'] = 'fail'
        self.assertEqual(report.regression(record, 1), 'breakage')
