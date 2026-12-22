"""Audit completed real pilot trajectories; do not use fixtures as runtime evidence."""
import json,os,unittest
from pathlib import Path
CASES=('dev_static_01','dev_ospf_01','dev_path_regression_01')
class AgentEvidenceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  value=os.environ.get('A1_AGENT_PILOT')
  if not value:raise unittest.SkipTest('Set A1_AGENT_PILOT to a completed real three-case B0/B1/A1/A2 run')
  cls.root=Path(value).resolve()
  if not all((cls.root/f'{cid}-{method}-0/summary.json').is_file() for cid in CASES for method in ('B0','B1','A1','A2')):
   raise unittest.SkipTest('Pilot incomplete; no success inferred')
 def read(self,path):return json.loads(path.read_text())
 def test_b1_one_request_and_first_requests_match_both_agents(self):
  for cid in CASES:
   b1=self.read(self.root/f'{cid}-B1-0/summary.json')
   self.assertEqual(b1['generation_calls'],1);self.assertEqual(b1['repair_count'],0)
   requests=[self.read(self.root/f'{cid}-{m}-0/round-0/request.json') for m in ('B1','A1','A2')]
   self.assertEqual(requests[0],requests[1]);self.assertEqual(requests[1],requests[2])
 def test_a1_feedback_is_constant_and_history_is_independent(self):
  for cid in CASES:
   directory=self.root/f'{cid}-A1-0';summary=self.read(directory/'summary.json')
   self.assertLessEqual(summary['generation_calls'],6)
   for index in range(summary['generation_calls']):
    request=self.read(directory/f'round-{index}/request.json')
    self.assertEqual(len(request['messages']),2+2*index)
    for turn in range(index):
     feedback=request['messages'][3+2*turn]['content']
     self.assertIn(feedback,('PASS','FAIL'))
     previous=self.read(directory/f'round-{turn}/raw-response.json')
     self.assertEqual(request['messages'][2+2*turn]['content'],previous['message']['content'])
 def test_cumulative_api_counts_and_clean_reset_evidence(self):
  for cid in CASES:
   for method in ('B1','A1','A2'):
    directory=self.root/f'{cid}-{method}-0';summary=self.read(directory/'summary.json');input_tokens=output_tokens=0
    for index in range(summary['generation_calls']):
     record=self.read(directory/f'round-{index}/record.json');raw=self.read(directory/f'round-{index}/raw-response.json')
     input_tokens+=raw['prompt_eval_count'];output_tokens+=raw['eval_count']
     self.assertEqual(record['cumulative']['input_tokens'],input_tokens)
     self.assertEqual(record['cumulative']['output_tokens'],output_tokens)
     self.assertEqual(record['repair_index'],index)
     for reset_path in (directory/f'round-{index}').rglob('reset-isolation.json'):
      reset=self.read(reset_path);self.assertTrue(reset['fresh_container_ids']);self.assertTrue(reset['other_resources_unchanged']);self.assertTrue(reset['source_files_unchanged'])
     if record['evaluation']['status']=='pass':
      self.assertEqual(index,summary['generation_calls']-1)
      self.assertTrue(all(r['status']=='pass' for r in record['evaluation']['reports']))
 def test_a2_contains_only_observed_violations_and_no_full_oracle(self):
  for cid in CASES:
   directory=self.root/f'{cid}-A2-0';summary=self.read(directory/'summary.json')
   for index in range(1,summary['generation_calls']):
    req=self.read(directory/f'round-{index}/request.json');feedback=json.loads(req['messages'][-1]['content'])
    self.assertEqual(set(feedback),{'status','errors'})
    self.assertEqual(feedback['status'],'fail')
    for error in feedback['errors']:self.assertEqual(set(error),{'device','property','expected','observed','evidence','tool'})
