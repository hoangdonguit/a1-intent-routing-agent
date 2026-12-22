"""Fair task-group routing and atomic budgeted feedback, no model/lab calls."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from a1_intent_routing.benchmark import effective_settings
from a1_intent_routing.recipes import recipe_request
from a1_intent_routing.context import repair_messages,EXPLICIT_REPAIR_INSTRUCTION
ROOT=Path(__file__).resolve().parents[1]

class TaskRecipeTests(unittest.TestCase):
    def settings(self):return effective_settings(json.loads((ROOT/'configs/experiment-v2.json').read_text()),3072,12288)
    def test_all8_public_inputs_are_isolated_and_group_selection_predeclared(self):
        entries=[e for e in json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries'] if e['split']=='dev']
        for entry in entries:
            public,topology,request,meta=recipe_request(ROOT,entry['case_id'],'dev','vietnamese',self.settings())
            body=json.loads(request['messages'][1]['content'])
            self.assertNotIn('specification',body);self.assertNotIn('oracle',body);self.assertNotIn('prefix_checks',body)
            self.assertIn('intent',body);self.assertEqual(meta['task_group'],entry['task_group'])
            self.assertEqual(meta['topology_view']=='bgp-host-lans',entry['task_group']=='ebgp_prefix')
        self.assertEqual(len(entries),8)
    def test_eval_and_structured_are_rejected_before_use(self):
        for split,mode in [('evaluation','vietnamese'),('dev','structured')]:
            with self.assertRaises(ValueError):recipe_request(ROOT,'dev_static_01',split,mode,self.settings())
    def test_prompt_drift_blocks_recipe(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);shutil.copytree(ROOT/'configs',root/'configs');shutil.copytree(ROOT/'prompts',root/'prompts')
            with (root/'prompts/frr-system-v1.txt').open('a') as p:p.write('\nchanged\n')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):recipe_request(root,'dev_static_01','dev','vietnamese',self.settings())
    def test_feedback_instruction_is_counted_before_error_trimming_and_a1_literal(self):
        class Guard:
            def measure(self,request):
                body=json.loads(request['messages'][-1]['content'])
                return {'within_budget':bool(body.get('instruction')) and len(body['errors'])<=1}
        request={'messages':[{'role':'system','content':'same'},{'role':'user','content':'public'}]}
        errors=[{'device':'R1','property':'p','expected':True,'observed':False,'evidence':['real-command.json'],'status':'fail','tool':'verifier'} for _ in range(2)]
        messages,selection=repair_messages(request['messages'],{'message':{'content':'latest'}},'A2',{'errors':errors},request,Guard(),EXPLICIT_REPAIR_INSTRUCTION)
        self.assertEqual(selection['errors_sent'],1)
        self.assertEqual(json.loads(messages[-1]['content'])['instruction'],EXPLICIT_REPAIR_INSTRUCTION)
        messages,_=repair_messages(request['messages'],{'message':{'content':'latest'}},'A1',{'errors':errors},request,Guard(),EXPLICIT_REPAIR_INSTRUCTION)
        self.assertEqual(messages[-1],{'role':'user','content':'FAIL'})

    def test_actual_trajectory_calls_share_initial_request_and_preserve_feedback_modes(self):
        from a1_intent_routing.agent import trajectory
        _,topology,request,_=recipe_request(ROOT,'dev_ebgp_prefix_01','dev','vietnamese',self.settings())
        routers=[n.name for n in topology.nodes if n.kind=='router']
        class Guard:
            def measure(self,payload):return {'within_budget':True,'prompt_tokens':3}
        class Client:
            def __init__(self):self.calls=[]
            def request(self,*args):return {'models':[{'name':request['model'],'context_length':12288}]},0
            def chat_once(self,payload,timeout,path):
                self.calls.append(deepcopy(payload))
                response={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{n:'hostname '+n+'\n' for n in routers}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
                path.write_text(json.dumps(response));return response,1
        clients={}
        with tempfile.TemporaryDirectory() as name:
            for method in ['B1','A1','A2']:
                client=Client();clients[method]=client;seen=[]
                def evaluate(*args):
                    seen.append(True)
                    return {'status':'pass' if len(seen)>1 else 'fail','errors':[{'device':'R1','property':'fixture','expected':True,'observed':False,'evidence':['fixture-command.json'],'tool':'fixture','status':'fail'}]}
                result=trajectory(method,request,routers,client,evaluate,Path(name)/method,context_guard=Guard(),feedback_instruction=EXPLICIT_REPAIR_INSTRUCTION)
                self.assertEqual(result['generation_calls'],1 if method=='B1' else 2)
            self.assertEqual(clients['B1'].calls[0],clients['A1'].calls[0]);self.assertEqual(clients['A1'].calls[0],clients['A2'].calls[0])
            self.assertEqual(clients['A1'].calls[1]['messages'][-1],{'role':'user','content':'FAIL'})
            self.assertEqual(json.loads(clients['A2'].calls[1]['messages'][-1]['content'])['instruction'],EXPLICIT_REPAIR_INSTRUCTION)

    def test_manifest_recipe_is_explicit_and_resume_reconstructs_same_manifest(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        import importlib.util
        sys.path.insert(0,str(ROOT/'scripts'))
        import run_benchmark as runner
        spec=importlib.util.spec_from_file_location('task_resume_control',ROOT/'ops/frozen_run_control.py');control=importlib.util.module_from_spec(spec);spec.loader.exec_module(control)
        with tempfile.TemporaryDirectory() as name:
            out=Path(name)/'run'
            command=['--split','dev','--method','B1','A1','A2','--repeat','3','--input-mode','vietnamese','--task-recipe','task-aware-dev-v1','--generation-timeout','900','--context-window','12288','--output-budget','3072','--reference-evidence','refs','--fault-evidence','faults','--out',str(out),'--manifest-only']
            with patch.object(runner,'recipe_readiness_evidence',return_value={}),patch.object(sys,'argv',['runner',*command]),redirect_stdout(StringIO()):self.assertEqual(runner.main(),0)
            manifest=json.loads((out/'manifest.json').read_text())
            self.assertEqual(manifest['task_recipe'],'task-aware-dev-v1');self.assertEqual(len(manifest['case_recipes']),8)
            resumed=control.resume_command(out,manifest)
            with patch.object(runner,'recipe_readiness_evidence',return_value={}),patch.object(sys,'argv',['runner',*resumed[2:],'--manifest-only']),redirect_stdout(StringIO()):self.assertEqual(runner.main(),0)
