import unittest
from a1_intent_routing import bgp_import_ab as a
class ImportABTest(unittest.TestCase):
 def test_only_IN_and_permit_map_changes(self):
  config='hostname R1\nrouter bgp 1\n address-family ipv4 unicast\n  network 192.168.1.0/24\n  neighbor 10.0.0.2 route-map OUT out\n exit-address-family\n'
  peer={'sender':'R1','peer_ip':'10.0.0.2','import_policy':'none'}
  b,changed=a.intervene({'R1':config},[peer]);text=b['R1']
  self.assertIn('neighbor 10.0.0.2 route-map OUT out',text);self.assertNotIn('match ',text);self.assertNotIn('set ',text)
  restored=text.replace('route-map '+a.MAP+' permit 10\nexit\n','').replace('  neighbor 10.0.0.2 route-map '+a.MAP+' in\n','')
  self.assertEqual(restored,config);self.assertEqual(len(changed),1)
 def test_existing_IN_not_overridden(self):
  config='router bgp 1\n address-family ipv4 unicast\n  neighbor 10.0.0.2 route-map OLD in\n'
  with self.assertRaises(ValueError):a.intervene({'R1':config},[{'sender':'R1','peer_ip':'10.0.0.2','import_policy':'none'}])
 def test_empty_JSON_never_evidence(self):
  for raw in [{},{'routes':{}},[]]:
   with self.assertRaises(ValueError):a.route_map(raw)
  self.assertEqual(a.route_map({'routes':{},'totalRoutes':0}),{})
 def test_conclusion_requires_same_sent_prefix_and_quality(self):
  left={'quality':True,'sent':True,'accepted':False};right={'quality':True,'sent':True,'accepted':True}
  self.assertEqual(a.conclusion(left,right),'same_prefix_sent_both_receiver_accepts_only_B')
  self.assertEqual(a.conclusion(dict(left,sent=False),right),'blocked_before_IN_effect_not_identified')
  self.assertEqual(a.conclusion(dict(left,quality=False),right),'insufficient_peer_evidence')

class ABRunnerTest(unittest.TestCase):
 def exercise(self,fail=False):
  import sys,tempfile,json
  from pathlib import Path
  from types import SimpleNamespace
  from contextlib import nullcontext
  from unittest.mock import patch
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ops'))
  import bgp_import_ab as runner
  calls=[]
  class FakeEvidence:
   def __init__(self,*args,**kwargs):pass
   def run(self,argv,**kwargs):
    calls.append(argv)
    if fail and 'reset' in argv:raise RuntimeError('deploy failed')
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)
   snapshots=[{'own':[]},{'own':['a','b']},{'own':['a','b']},{'own':['c','d']}]
   with patch.object(runner,'OUT',out),patch.object(runner,'check',return_value={'variants':['A','B'],'peers':[]}),patch.object(runner.os,'geteuid',return_value=0),patch.object(runner,'acquire',return_value=nullcontext()),patch.object(runner,'Evidence',FakeEvidence),patch.object(runner,'inventory',side_effect=snapshots),patch.object(runner,'isolation_changes',return_value={'other_resources_unchanged':True}),patch.object(runner,'load_case',return_value=({},SimpleNamespace(nodes=[1,2]),{},out)),patch.object(runner,'native'),patch.object(runner,'capture',return_value={}),patch.object(runner,'summarize',return_value={}),patch.object(runner.subprocess,'check_output',return_value=''),patch.object(runner.signal,'signal'):
    runner.run()
    state=json.loads((out/'run-state.json').read_text())
    with self.assertRaises(RuntimeError):runner.run()
  return state,calls
 def test_exactly_two_deploys_and_no_restore_deploy(self):
  state,calls=self.exercise()
  self.assertEqual(state['deploys_started'],2)
  self.assertEqual(sum('reset' in cmd for cmd in calls),2)
  self.assertEqual(state['restore']['status'],'pass')
 def test_failure_does_not_retry_and_still_restores(self):
  state,calls=self.exercise(True)
  self.assertEqual(state['deploys_started'],1)
  self.assertEqual(sum('reset' in cmd for cmd in calls),1)
  self.assertTrue(any('six_lab.py' in str(cmd) and 'destroy' in cmd for cmd in calls))
