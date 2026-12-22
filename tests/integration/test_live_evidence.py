"""Audit real suite artifacts only. Not included in offline test discovery.

A1_LIVE_SUITE=runs/verifiers/<stamp> PYTHONPATH=src python3 -m unittest discover -s tests/integration -v
"""
import json
import os
from pathlib import Path
import unittest


class LiveEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('A1_LIVE_SUITE')
        if not value:
            raise unittest.SkipTest('Set A1_LIVE_SUITE to an actual completed lab run; no fixtures used')
        cls.root=Path(value).resolve()
        cls.suite=json.loads((cls.root/'suite.json').read_text())
        cls.results=[json.loads(Path(e['result']).read_text()) for e in cls.suite['entries']]

    def test_references_pass_real_commands_and_trace_evidence(self):
        refs=[r for r in self.results if r['variant']=='reference']
        self.assertEqual({r['case_id'] for r in refs},{'dev_static_01','dev_ospf_01','dev_path_regression_01'})
        for result in refs:
            with self.subTest(case=result['case_id']):
                self.assertEqual(result['status'],'pass')
                self.assertTrue(result['lab_applied'])
                self.assertEqual(len(result['syntax']['checks']),6)
                checks=result['lab']['checks']
                self.assertTrue(any(c['property'].endswith('.path') for c in checks))
                for check in checks:
                    self.assertEqual(check['status'],'pass')
                    self.assertTrue(check['evidence'])
                    for evidence in check['evidence']:
                        self.assertTrue(Path(evidence).is_file())
                    if check['property'].endswith('.path'):
                        self.assertEqual(check['observed'],check['expected'])
                        raw=json.loads(Path(check['evidence'][0]).read_text())
                        self.assertIn('traceroute',raw['argv'])
                        self.assertIn('192.168.',raw['stdout'])

    def test_fault_detection_and_ecmp_are_reported_honestly(self):
        self.assertTrue(self.suite['all_assertions_pass'])
        for result in self.results:
            if result['variant']=='syntax':
                self.assertEqual(result['status'],'fail')
                self.assertFalse(result['lab_applied'])
                self.assertTrue(any(c['status']=='fail' for c in result['syntax']['checks']))
            elif result['variant']=='ecmp':
                self.assertEqual(result['status'],'environment_error')
                self.assertTrue(result['lab']['unsupported'])
            elif result['variant'] in ('missing_route','wrong_path','regression'):
                self.assertEqual(result['status'],'fail')
                self.assertTrue(result['lab']['errors'])

    def test_each_applied_candidate_has_fresh_container_ids_and_unchanged_other_resources(self):
        for entry,result in zip(self.suite['entries'],self.results):
            if not result['lab_applied']:
                continue
            evidence=Path(entry['result']).parent/'reset-isolation.json'
            reset=json.loads(evidence.read_text())
            self.assertTrue(reset['fresh_container_ids'])
            self.assertTrue(reset['other_resources_unchanged'])
            self.assertTrue(reset['source_files_unchanged'])
            before=set(reset['before']['own']); after=set(reset['after']['own'])
            self.assertEqual(len(after),6)
            self.assertFalse(before.intersection(after))
