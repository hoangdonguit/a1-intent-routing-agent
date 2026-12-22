import unittest,tempfile,json
from pathlib import Path
from a1_intent_routing import bgp_patch_acceptance as a
from a1_intent_routing.bgp_parent_target_witnesses import align
class WitnessBridgeTest(unittest.TestCase):
 def fixture(self,d,action='DENY',direction='out',bf='pass'):
  root=Path(d);binding={'Node':'r1','Remote_IP':'10.0.0.2','Export_Policy':['actual-out']}
  pairs=root/'bindings.json';pairs.write_text(json.dumps([binding]));pf=root/'policy.json';pf.write_text(json.dumps({'binding':binding,'direction':direction,'input_prefix':'192.168.2.0/24','rows':[{'Node':'r1','Policy_Name':'actual-out','Action':action}]}))
  c={'device':'R1','property':'export_policy:10.0.0.2:192.168.2.0/24','property_id':'R1:export_policy:10.0.0.2:192.168.2.0/24','expected':'DENY','observed':'PERMIT','status':'fail','quality':'verified','tool':'bgp_export_tester'}
  key=a.property_key('scope','bgp_export_tester',c)
  before=a.seal({'scope':'scope','ir_sha256':'parent','observations':{key:c},'files':{},'blocked':[],'grader_status':'fail','full_pass':False})
  report=root/'result.json';report.write_text(json.dumps({'reports':[{'tool':'batfish_verifier','status':bf},{'tool':'bgp_export_tester','checks':[{'device':'R1','property':'policy_probe:10.0.0.2:192.168.2.0/24','observed':action,'evidence':[str(pairs),str(pf)]}]}]}))
  after=a.seal({'scope':'scope','ir_sha256':'candidate','observations':{},'files':{str(report):a.sha(report)},'blocked':[] if bf=='pass' else ['incomplete_report:batfish_verifier'],'grader_status':'pass' if bf=='pass' else 'environment_error','full_pass':bf=='pass','result':str(report)})
  return before,after,key
 def test_actual_DENY_matches_historical_target(self):
  with tempfile.TemporaryDirectory() as d:
   before,after,key=self.fixture(d);out=align(before,after)
   self.assertEqual(out['observations'][key]['observed'],'DENY');self.assertTrue(a.verify_snapshot(out))
   self.assertTrue(a.decide(before,out,[key])['promote']);self.assertEqual(out['full_pass'],after['full_pass'])
 def test_PERMIT_never_converted_to_positive(self):
  with tempfile.TemporaryDirectory() as d:
   before,after,key=self.fixture(d,'PERMIT');out=align(before,after)
   self.assertEqual(out['observations'][key]['status'],'fail');self.assertFalse(a.decide(before,out,[key])['promote'])
 def test_wrong_direction_is_missing_evidence(self):
  with tempfile.TemporaryDirectory() as d:
   before,after,key=self.fixture(d,direction='in');out=align(before,after)
   self.assertNotIn(key,out['observations']);self.assertFalse(a.decide(before,out,[key])['promote'])
 def test_coverage_E_never_waived(self):
  with tempfile.TemporaryDirectory() as d:
   before,after,key=self.fixture(d,bf='environment_error');out=align(before,after)
   self.assertFalse(out['full_pass']);self.assertFalse(a.decide(before,out,[key])['promote'])
