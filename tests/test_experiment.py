"""Offline invariants; these tests never claim a live integration result."""
import json,tempfile,unittest
from pathlib import Path
from a1_intent_routing.evaluation import combine,repair_feedback
from a1_intent_routing.agent import trajectory
from a1_intent_routing.batfish import trace_result
from a1_intent_routing.synet import render,AdapterError

class FeedbackTests(unittest.TestCase):
 def test_a1_payload_has_no_side_channel(self):
  for count in (0,1,10):
   evaluation={'status':'fail','errors':[{'device':'SECRET_ROUTER','property':'secret','expected':'SECRET','observed':count,'status':'fail'}]*count}
   self.assertEqual(repair_feedback('A1',evaluation),'FAIL')
  with self.assertRaises(ValueError):repair_feedback('A1',{'status':'environment_error'})
 def test_missing_tool_empty_evidence_and_disagreement_never_pass(self):
  good=lambda tool:dict(tool=tool,status='pass',checks=[dict(property_id='traffic:1',status='pass',evidence=['real.json'])])
  self.assertEqual(combine([good('syntax_checker')])['status'],'environment_error')
  r=[good(t) for t in ('syntax_checker','batfish_verifier','lab_ping_tester')]
  self.assertEqual(combine(r)['status'],'pass')
  r[-1]['checks'][0]['status']='fail';r[-1]['status']='fail'
  self.assertEqual(len(combine(r)['disagreements']),1)
 def test_truncated_trace_inventory_cannot_prove_all_paths(self):
  rows=[{'count':2,'traces':[{'disposition':'ACCEPTED','path':['h1','r1','h2']}]}]
  self.assertEqual(trace_result(rows,['H1','R1','H2']),'environment_error')
  rows[0]['count']=1;self.assertEqual(trace_result(rows,['H1','R1','H2']),'pass')
 def test_adapter_refuses_to_rescue_nonadjacent_solver_tuple(self):
  with self.assertRaises(AdapterError):render({'ospf_costs':[],'static_routes':{'R1':[['H2','R1','R9']]}},{'networks':{'H2':'192.168.2.0/24'},'peers':[]},{'R1':'hostname R1\n'})
 def test_trajectories_budget_history_and_one_pass(self):
  class Client:
   def __init__(self):self.requests=[]
   def chat_once(self,payload,timeout,path):
    self.requests.append(payload)
    r={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
    path.write_text(json.dumps(r));return r,1
  req={'messages':[{'role':'system','content':'frozen'},{'role':'user','content':'public'}]}
  def failed(*args):return {'status':'fail','errors':[{'device':'SECRET','property':'route','expected':'private','observed':False,'evidence':['e'],'status':'fail'}]}
  with tempfile.TemporaryDirectory() as d:
   c=Client();r=trajectory('A1',req,['R1'],c,failed,Path(d)/'a1')
   self.assertEqual(len(c.requests),6);self.assertEqual(r['cumulative']['input_tokens'],18)
   for p in c.requests[1:]:self.assertEqual(p['messages'][-1]['content'],'FAIL');self.assertNotIn('SECRET',json.dumps(p))
   c=Client();r=trajectory('B1',req,['R1'],c,failed,Path(d)/'b1')
   self.assertEqual(len(c.requests),1);self.assertEqual(r['repair_count'],0)

class StatusRegressionTests(unittest.TestCase):
 def test_unknown_status_and_inconsistent_report_cannot_become_pass(self):
  r={'tool':'test','status':'unsupported','checks':[{'status':'pass','evidence':['x']}]}
  self.assertEqual(combine([r],required_tools=['test'])['status'],'environment_error')
  r={'tool':'test','status':'pass','checks':[{'status':'fail','evidence':['x']}]}
  self.assertEqual(combine([r],required_tools=['test'])['status'],'fail')

class AgentEnvironmentTests(unittest.TestCase):
 def test_infrastructure_exception_never_becomes_a1_feedback(self):
  class Client:
   def __init__(self):self.requests=[]
   def chat_once(self,payload,timeout,path):
    self.requests.append(payload)
    r={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})}}
    path.write_text(json.dumps(r));return r,.01
  request={'messages':[{'role':'system','content':'initial'},{'role':'user','content':'public'}]}
  def broken(*args):raise RuntimeError('SECRET_DEVICE / oracle-like infrastructure detail')
  with tempfile.TemporaryDirectory() as d:
   client=Client();result=trajectory('A1',request,['R1'],client,broken,Path(d)/'blocked')
   self.assertEqual(result['status'],'environment_error')
   self.assertEqual(len(client.requests),1)
   self.assertEqual(len(request['messages']),2)
   self.assertNotIn('SECRET_DEVICE',json.dumps(client.requests))

class GuardedTrajectoryTests(unittest.TestCase):
 def test_context_block_makes_zero_generation_calls(self):
  class Guard:
   def measure(self,p):return {'within_budget':False,'prompt_tokens':10000}
  class Client:
   def chat_once(self,*args):raise AssertionError('Must not generate past context limit')
  with tempfile.TemporaryDirectory() as d:
   result=trajectory('B1',{'messages':[{'role':'user','content':'public'}]},['R1'],Client(),None,Path(d)/'blocked',context_guard=Guard())
   self.assertEqual(result['generation_calls'],0);self.assertEqual(result['status'],'environment_error')
 def test_latest_history_preserves_initial_and_a1_has_no_error_side_channel(self):
  class Guard:
   def measure(self,p):return {'within_budget':True,'prompt_tokens':3}
  class Client:
   def __init__(self):self.requests=[]
   def request(self,*args):return {'models':[{'name':'qwen','context_length':8192}]},0
   def chat_once(self,payload,timeout,path):
    self.requests.append(payload);r={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000};path.write_text(json.dumps(r));return r,1
  initial=[{'role':'system','content':'unchanged'},{'role':'user','content':'public'}]
  def fail(*args):return {'status':'fail','errors':[{'status':'fail','device':'PRIVATE','property':'route'}]}
  with tempfile.TemporaryDirectory() as d:
   client=Client();result=trajectory('A1',{'model':'qwen','options':{'num_ctx':8192},'messages':initial},['R1'],client,fail,Path(d)/'a1',context_guard=Guard())
   self.assertEqual(result['generation_calls'],6)
   for request in client.requests[1:]:
    self.assertEqual(request['messages'][:2],initial);self.assertEqual(len(request['messages']),4);self.assertEqual(request['messages'][-1]['content'],'FAIL');self.assertNotIn('PRIVATE',json.dumps(request))
 def test_api_token_disagreement_stops_without_evaluation(self):
  class Guard:
   def measure(self,p):return {'within_budget':True,'prompt_tokens':100}
  class Client:
   def chat_once(self,payload,timeout,path):
    response={'prompt_eval_count':50,'eval_count':2,'total_duration':1000000000};path.write_text(json.dumps(response));return response,.1
  def evaluate(*args):raise AssertionError('Unverified truncated input must not be scored as valid generation')
  with tempfile.TemporaryDirectory() as d:
   result=trajectory('B1',{'messages':[]},['R1'],Client(),evaluate,Path(d)/'mismatch',context_guard=Guard())
   self.assertEqual(result['generation_calls'],1);self.assertEqual(result['status'],'environment_error')

class SnapshotIsolationTests(unittest.TestCase):
 def test_long_identical_case_suffix_in_two_runs_never_reuses_snapshot(self):
  from a1_intent_routing.batfish import snapshot_name
  a='/tmp/run-one/dev_path_regression_01-A1-0/round-5/evaluation/batfish'
  b='/tmp/run-two/dev_path_regression_01-A1-0/round-5/evaluation/batfish'
  self.assertNotEqual(snapshot_name(a),snapshot_name(b))
  self.assertEqual(snapshot_name(a),snapshot_name(a))
