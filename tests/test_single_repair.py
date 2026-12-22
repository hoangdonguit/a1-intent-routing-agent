"""Diagnostic one-call cap and unchanged current feedback; no live model/lab."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import importlib.util,json,sys,tempfile,unittest
from unittest.mock import patch
from a1_intent_routing.agent import trajectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('saved_repair',ROOT/'scripts/saved_candidate_repair.py');pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)

class Guard:
    def measure(self,p):return {'within_budget':True,'prompt_tokens':3}

class Client:
    def __init__(self):self.requests=[]
    def request(self,*args):return {'models':[{'name':'qwen','context_length':8192}]},0
    def chat_once(self,payload,timeout,path):
        self.requests.append(deepcopy(payload))
        r={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
        path.write_text(json.dumps(r));return r,1

class SingleRepairTests(unittest.TestCase):
    def request(self):return {'model':'qwen','messages':[{'role':'system','content':'frozen v2'},{'role':'user','content':'same public input'},{'role':'assistant','content':'same failed candidate'},{'role':'user','content':'FAIL'}],'options':{'num_ctx':8192,'num_predict':2048}}
    def test_diagnostic_cap_makes_one_call_for_either_feedback_method(self):
        for method in ('A1','A2'):
            with tempfile.TemporaryDirectory() as name:
                client=Client();request=self.request();before=deepcopy(request)
                result=trajectory(method,request,['R1'],client,lambda *a:{'status':'fail','errors':[]},Path(name)/'run',context_guard=Guard(),generation_limit=1)
                self.assertEqual(result['generation_calls'],1);self.assertEqual(len(client.requests),1)
                self.assertEqual(client.requests[0],before);self.assertEqual(request,before)
                self.assertEqual(result['stop_reason'],'diagnostic_generation_limit')
    def test_default_benchmark_still_allows_six_calls(self):
        with tempfile.TemporaryDirectory() as name:
            client=Client();r=trajectory('A1',self.request(),['R1'],client,lambda *a:{'status':'fail','errors':[]},Path(name)/'run',context_guard=Guard())
            self.assertEqual(r['generation_calls'],6);self.assertEqual(r['stop_reason'],'repair_budget_exhausted')
    def test_invalid_diagnostic_limits_fail_before_call_or_output(self):
        for method,limit in [('A1',0),('A1',7),('A2',True),('B1',2)]:
            with tempfile.TemporaryDirectory() as name:
                path=Path(name)/'run';client=Client()
                with self.assertRaises(ValueError):trajectory(method,self.request(),['R1'],client,None,path,generation_limit=limit)
                self.assertFalse(path.exists());self.assertFalse(client.requests)
    def source(self,observed=None,count=1):
        request=self.request();request['messages']=request['messages'][:2]
        response={'message':{'content':'EXACT FROZEN SOURCE CANDIDATE'}}
        errors=[{'device':'R'+str(i+1),'property':'daemon_load','expected':['bgpd'],'observed':observed or {'returncode':13,'stdout':'% Can not configure the local system as neighbor','stderr':'neighbor 192.0.2.1 remote-as 64512'},'evidence':['source-command.json'],'tool':'syntax_checker','status':'fail'} for i in range(count)]
        return {'case_id':'diagnostic'},request,response,{'evaluation':{'status':'fail','errors':errors}},SimpleNamespace(nodes=[SimpleNamespace(name='R1',kind='router')])
    def test_pair_differs_only_feedback_and_a2_keeps_recorded_details(self):
        src=self.source()
        with patch.object(pilot,'source_data',return_value=src):branches=pilot.make_pair('diagnostic',1,'daemon_load',Guard())
        a,b=[deepcopy(x['payload']) for x in branches]
        self.assertEqual(a['messages'][2]['content'],'EXACT FROZEN SOURCE CANDIDATE')
        feedback=json.loads(b['messages'][-1]['content'])
        self.assertEqual(feedback['errors'][0]['observed'],src[3]['evaluation']['errors'][0]['observed'])
        self.assertEqual(a['messages'][-1]['content'],'FAIL')
        b['messages'][-1]=a['messages'][-1];self.assertEqual(a,b)
    def test_preparation_stops_if_existing_builder_crops_observation(self):
        with patch.object(pilot,'source_data',return_value=self.source({'stderr':'x'*1300})):
            with self.assertRaisesRegex(RuntimeError,'cropped/changed'):pilot.make_pair('diagnostic',1,'daemon_load',Guard())
    def test_preparation_stops_if_existing_builder_omits_error_for_context(self):
        class TightGuard(Guard):
            def measure(self,p):
                try:count=len(json.loads(p['messages'][-1]['content'])['errors'])
                except (ValueError,KeyError):count=0
                return {'within_budget':count<=1,'prompt_tokens':3}
        with patch.object(pilot,'source_data',return_value=self.source(count=2)):
            with self.assertRaisesRegex(RuntimeError,'omitted source errors'):pilot.make_pair('diagnostic',1,'daemon_load',TightGuard())
