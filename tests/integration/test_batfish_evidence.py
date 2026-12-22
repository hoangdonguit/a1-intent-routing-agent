"""Audit artifacts from a real Batfish suite. No mocks are integration evidence."""
import json,os,unittest
from pathlib import Path
class BatfishEvidence(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  root=os.environ.get('A1_BATFISH_SUITE')
  if not root:raise unittest.SkipTest('Set A1_BATFISH_SUITE to a real completed calibration suite')
  cls.root=Path(root);cls.suite=json.loads((cls.root/'suite.json').read_text())
 def test_references_and_fault_controls_have_query_evidence(self):
  self.assertTrue(self.suite['all_assertions_pass'])
  self.assertEqual(len(self.suite['entries']),8)
  for entry in self.suite['entries']:
   report=json.loads(Path(entry['report']).read_text())
   self.assertEqual(report['status'],entry['expected'])
   for check in report['checks']:
    for path in check['evidence']:self.assertTrue(Path(path).is_file())
   self.assertTrue(any(c['property']=='initIssues' for c in report['checks']))
 def test_wrong_path_is_reachable_but_not_accepted(self):
  row=next(e for e in self.suite['entries'] if e['variant']=='wrong_path')
  checks=json.loads(Path(row['report']).read_text())['checks']
  self.assertTrue(all(c['status']=='pass' for c in checks if c['property'].endswith(':reachability')))
  self.assertTrue(any(c['status']=='fail' for c in checks if c['property'].endswith(':path')))
 def test_missing_return_route_preserves_directional_results(self):
  row=next(e for e in self.suite['entries'] if e['variant']=='missing_route')
  checks=json.loads(Path(row['report']).read_text())['checks']
  observed=[c['status'] for c in checks if c['property'].endswith(':reachability')]
  self.assertEqual(observed,['pass','fail'])

class BenchmarkFaultEvidence(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  root=os.environ.get('A1_BENCHMARK_FAULTS')
  if not root:raise unittest.SkipTest('Set A1_BENCHMARK_FAULTS to real benchmark negative-control artifacts')
  cls.root=Path(root);cls.summary=json.loads((cls.root/'summary.json').read_text())
 def test_each_fault_fails_the_target_property_with_real_tool_evidence(self):
  self.assertTrue(self.summary['all_assertions_pass'])
  self.assertEqual(len(self.summary['entries']),8)
  for entry in self.summary['entries']:
   result=json.loads(Path(entry['result']).read_text())
   self.assertEqual(result['status'],'fail')
   self.assertEqual(result['reports'][0]['tool'],'syntax_checker')
   self.assertEqual(result['reports'][0]['status'],'pass')
   failures=[c for report in result['reports'] for c in report['checks'] if c['property']==entry['target']['property'] and c['status']=='fail']
   self.assertTrue(failures)
   for check in failures:
    for evidence in check['evidence']:self.assertTrue(Path(evidence).is_file())
