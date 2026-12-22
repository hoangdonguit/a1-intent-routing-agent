import unittest
from a1_intent_routing.analysis import paired_bootstrap
class PairedAnalysisTests(unittest.TestCase):
 def test_repeats_remain_within_case_and_modes_cannot_mix(self):
  rows=[{'case_id':cid,'task_group':group,'repeat':r,'method':m,'status':status,'input_mode':'structured'}
        for cid,group in [('c1','static'),('c2','ospf')] for r in range(3)
        for m,status in [('A2','pass'),('B1','fail')]]
  result=paired_bootstrap(rows,'A2','B1',samples=100)
  self.assertEqual(result['denominators']['paired_cases'],2)
  self.assertEqual(result['denominators']['paired_trials'],6)
  self.assertEqual(result['ci95'],[1,1])
  with self.assertRaises(ValueError):paired_bootstrap(rows+[dict(rows[0],input_mode='vietnamese')],'A2','B1')
  with self.assertRaises(ValueError):paired_bootstrap(rows+[rows[0]],'A2','B1')
 def test_environment_is_excluded_and_denominator_preserved(self):
  rows=[dict(case_id='c',task_group='static',repeat=0,input_mode='structured',method=m,status=s) for m,s in [('A2','pass'),('B1','environment_error')]]
  with self.assertRaisesRegex(ValueError,'No scoreable'):paired_bootstrap(rows,'A2','B1')
