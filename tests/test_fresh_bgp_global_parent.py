import json,sys,tempfile,unittest
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ops'))
from a1_intent_routing import fresh_bgp_global_parent as g,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
class GlobalParentTest(unittest.TestCase):
 def parent(self):
  return {'version':'bgp-plan-v1','policies':[],'devices':[{'id':'R1','asn':65001,'originate':[],'peers':[{'id':'peer1','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'none','export':'none'}]}]}
 def build(self,guard):
  parent=self.parent()
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'result.json';p.write_text('{"errors":[]}')
   frame={'result':str(p),'observations':{},'grader_status':'fail'}
   return g.patch_request({'messages':[{'role':'system','content':'s'},{'role':'user','content':'public'}],'options':{'num_predict':4096}},parent,frame,'own-parent','control',guard)
 def test_exact_parent_no_fabricated_policy_and_control_budget(self):
  payload,binding,_=self.build(SimpleNamespace(measure=lambda p:{'within_budget':True}))
  actual=json.loads(payload['messages'][-2]['content'])['current_ir']
  self.assertEqual(actual,self.parent());self.assertEqual(actual['policies'],[])
  self.assertEqual(payload['options']['num_predict'],1536)
  self.assertEqual(binding['parent_sha256'],admission.ir_hash(self.parent()))
 def test_explicit_capacity_error(self):
  with self.assertRaises(g.ContextCapacityError):self.build(SimpleNamespace(measure=lambda p:{'within_budget':False,'prompt_tokens':13000}))
 def test_atomic_supports_none_and_keeps_other_direction(self):
  parent=self.parent();before=deepcopy(parent)
  wire={'version':atomic.VERSION,'actions':[{'op':'set_peer_policy','device_id':'R1','peer_id':'peer1','direction':'export','policy':{'rules':[],'default':'deny'}}]}
  after=atomic.apply(parent,wire)
  self.assertEqual(parent,before);self.assertEqual(after['devices'][0]['peers'][0]['import'],'none')
  self.assertNotEqual(after['devices'][0]['peers'][0]['export'],'none')
 def test_error_classification_does_not_label_adapter_as_context(self):
  import continue_fresh_bgp_global as c
  with tempfile.TemporaryDirectory() as d,patch.object(c,'OUT',Path(d)),patch.object(c,'_original_summary',return_value={}),patch.object(c.runner,'save'):
   state={'calls_started':2,'cases':{c.CID:{'terminal':'context_blocked_before_call','context_error':'bad adapter'}}}
   c.summarize(state)
   self.assertEqual(state['cases'][c.CID]['terminal'],'request_build_blocked_before_call')
