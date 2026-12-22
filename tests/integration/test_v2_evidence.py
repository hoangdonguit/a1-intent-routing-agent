"""Audit complete real v2 artifacts; never substitute mocks for live verification."""
import json, os, unittest
from pathlib import Path

class V2EvidenceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  value=os.environ.get('A1_V2_ACCEPTANCE')
  if not value:raise unittest.SkipTest('Set A1_V2_ACCEPTANCE to a completed real v2 acceptance workflow')
  cls.root=Path(value).resolve()
  if not (cls.root/'workflow.json').exists():raise unittest.SkipTest('Workflow is still running; no completion inferred')
 @staticmethod
 def read(path):return json.loads(path.read_text())
 def test_references_faults_and_restore(self):
  refs=self.read(self.root/'references/summary.json')['records']
  self.assertEqual(len(refs),8);self.assertTrue(all(r['status']=='pass' for r in refs))
  faults=self.read(self.root/'faults/summary.json')
  self.assertEqual(len(faults['entries']),8);self.assertTrue(faults['all_assertions_pass'])
  self.assertEqual(set(faults['coverage']),{'syntax','batfish','lab'})
  self.assertTrue(all(r['observed']=='fail' and r['assertion_pass'] for r in faults['entries']))
  self.assertEqual(self.read(self.root/'restore.json'),{'six_destroy_exit':0,'triangle_reset_exit':0})
 def pilots(self):
  workflow=self.read(self.root/'workflow.json');self.assertEqual(workflow['status'],'completed')
  for mode,count in [('structured',32),('vietnamese',24)]:
   directory=self.root/f'{mode}-pilot'
   if mode=='vietnamese' and not workflow.get('vietnamese_requested'):continue
   self.assertEqual(len(self.read(directory/'results.json')),count)
   yield directory
 def test_budget_context_and_cumulative_tokens(self):
  for pilot in self.pilots():
   for path in pilot.glob('*-*/summary.json'):
    summary=self.read(path)
    if summary.get('method') not in ('B1','A1','A2'):continue
    self.assertEqual(summary['context_policy'],'exact_initial_plus_latest')
    self.assertLessEqual(summary['generation_calls'],1 if summary['method']=='B1' else 6)
    inputs=outputs=0;called=0
    for directory in sorted(path.parent.glob('round-*')):
     record=self.read(directory/'record.json')
     if not record['generation_called']:continue
     called+=1;raw=self.read(directory/'raw-response.json')
     preflight=record['context_preflight'];self.assertTrue(preflight['within_budget'])
     self.assertEqual(preflight['prompt_tokens'],raw['prompt_eval_count'])
     self.assertGreaterEqual(record['actual_context_length'],8192)
     inputs+=raw['prompt_eval_count'];outputs+=raw['eval_count']
     self.assertEqual(record['cumulative']['input_tokens'],inputs)
     self.assertEqual(record['cumulative']['output_tokens'],outputs)
    self.assertEqual(called,summary['generation_calls'])
 def test_same_initial_request_and_private_a1_feedback(self):
  for pilot in self.pilots():
   for path in pilot.glob('*-B1-0/round-0/request.json'):
    cid=path.parents[1].name[:-5]
    first=self.read(path)
    for method in ('A1','A2'):
     trial=pilot/f'{cid}-{method}-0';self.assertEqual(first,self.read(trial/'round-0/request.json'))
     for directory in sorted(trial.glob('round-*')):
      index=int(directory.name.split('-')[1]);request=self.read(directory/'request.json')
      self.assertEqual(len(request['messages']),2 if index==0 else 4)
      self.assertEqual(request['messages'][:2],first['messages'])
      if index:
       previous=self.read(trial/f'round-{index-1}/raw-response.json')
       self.assertEqual(request['messages'][2]['content'],previous['message']['content'])
       if method=='A1':self.assertEqual(request['messages'][3]['content'],'FAIL')
       else:
        feedback=json.loads(request['messages'][3]['content'])
        self.assertEqual(set(feedback),{'status','errors'})
        for error in feedback['errors']:self.assertEqual(set(error),{'device','property','expected','observed','evidence','tool'})

 def test_live_capture_matches_directed_reachability(self):
  for folder in ('references','faults'):
   for path in (self.root/folder).glob('*/result.json'):
    result=self.read(path);self.assertEqual(result['disagreements'],[])
    lab=next(r for r in result['reports'] if r['tool']=='lab_ping_tester')
    checks=[c for c in lab['checks'] if c.get('property_id','').endswith(':reachability')]
    self.assertTrue(checks)
    for check in checks:
     index=check['property_id'].split(':')[1]
     capture_root=next(path.parent.rglob('packet-captures'))
     captures={p.stem:self.read(p) for p in (capture_root/f'flow-{index}').glob('*.json') if not p.name.endswith('.ready.json')}
     self.assertTrue(captures);self.assertTrue(all(c['status']=='pass' for c in captures.values()))
     # Every worker records only the intended directed echo request flow.
     flows={(c['source'],c['destination']) for c in captures.values()}
     self.assertEqual(len(flows),1)
     receiver=next((node for node in captures if node.startswith('H')),None)
     self.assertIsNotNone(receiver)
     delivered=bool(captures[receiver]['packets'])
     self.assertEqual(check['observed']['directed_delivery'],delivered)

class V2ControlsEvidenceTests(unittest.TestCase):
 """Finished verifier stages can be audited while the model pilot continues."""
 read=staticmethod(V2EvidenceTests.read)
 @classmethod
 def setUpClass(cls):
  value=os.environ.get('A1_V2_CONTROLS')
  if not value:raise unittest.SkipTest('Set A1_V2_CONTROLS to real reference/fault stages')
  cls.root=Path(value).resolve()
  if not (cls.root/'faults/summary.json').exists():raise unittest.SkipTest('Fault stage incomplete')
 def test_all_reference_and_targeted_fault_checks(self):
  refs=self.read(self.root/'references/summary.json')['records']
  self.assertEqual(len(refs),8);self.assertTrue(all(r['status']=='pass' for r in refs))
  faults=self.read(self.root/'faults/summary.json')
  self.assertEqual(len(faults['entries']),8);self.assertTrue(faults['all_assertions_pass'])
  self.assertTrue(all(r['observed']=='fail' and r['assertion_pass'] for r in faults['entries']))
 test_live_capture_matches_directed_reachability=V2EvidenceTests.test_live_capture_matches_directed_reachability
