"""Output-cap override/manifest/payload contracts; never call a live model or lab."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from a1_intent_routing.benchmark import effective_settings,model_request
from a1_intent_routing.agent import trajectory
from a1_intent_routing.context import ContextGuard

ROOT=Path(__file__).resolve().parents[1]


class OutputBudgetTests(unittest.TestCase):
    def test_generation_deadline_manifest_and_resume_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'manifest'
            command=[sys.executable,str(ROOT/'scripts/run_benchmark.py'),'--split','dev','--case','dev_static_01',
                     '--method','B1','A1','A2','--input-mode','vietnamese','--repeat','1','--manifest-only',
                     '--generation-timeout','900','--out',str(out)]
            result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            manifest=json.loads((out/'manifest.json').read_text())
            self.assertEqual(manifest['timeouts_seconds']['generation'],900)
            self.assertEqual(manifest['settings']['generation_timeout_seconds'],900)
            baseline=self.settings()
            _,_,before=model_request(ROOT,'dev_static_01','dev','vietnamese',baseline)
            baseline['generation_timeout_seconds']=900
            _,_,after=model_request(ROOT,'dev_static_01','dev','vietnamese',baseline)
            self.assertEqual(before,after)
            changed=command.copy();changed[changed.index('900')]='300'
            result=subprocess.run([*changed,'--resume'],cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Resume manifest mismatch',result.stderr)

    def test_invalid_generation_deadline_does_not_create_run(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'invalid'
            command=[sys.executable,str(ROOT/'scripts/run_benchmark.py'),'--split','dev','--method','B1',
                     '--input-mode','vietnamese','--manifest-only','--generation-timeout','0','--out',str(out)]
            result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(out.exists())

    def test_context_cli_is_recorded_in_manifest_and_resume_rejects_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'manifest'
            command=[sys.executable,str(ROOT/'scripts/run_benchmark.py'),'--split','dev',
                     '--case','dev_static_01','--method','B1','A1','A2','--input-mode','vietnamese',
                     '--repeat','1','--manifest-only','--output-budget','3072','--context-window','12288','--out',str(out)]
            result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            manifest=json.loads((out/'manifest.json').read_text())
            self.assertEqual(manifest['settings']['options']['num_ctx'],12288)
            self.assertEqual(manifest['settings']['options']['num_predict'],3072)
            changed=command.copy();changed[changed.index('12288')]='8192'
            result=subprocess.run([*changed,'--resume'],cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Resume manifest mismatch',result.stderr)

    def test_context_override_is_local_and_updates_only_estimate(self):
        base=self.settings();original=json.loads(json.dumps(base))
        changed=effective_settings(base,3072,12288)
        self.assertEqual(base,original)
        self.assertEqual(changed['options']['num_ctx'],12288)
        self.assertEqual(changed['options']['num_predict'],3072)
        self.assertEqual(changed['context_policy']['reserve_output_tokens'],3072)
        self.assertEqual(changed['kv_estimate']['context'],12288)
        self.assertEqual(changed['kv_estimate']['estimated_kv_bytes'],1811939328)
        for invalid in (0,-1,True,1.5,base['model']['maximum_context']+1):
            with self.assertRaises(ValueError):effective_settings(base,context_window=invalid)

    def settings(self):
        return json.loads((ROOT/'configs/experiment-v2.json').read_text())

    def test_default_is_exact_and_override_does_not_mutate_input(self):
        base=self.settings();original=json.loads(json.dumps(base))
        self.assertEqual(effective_settings(base),original)
        changed=effective_settings(base,3072)
        self.assertEqual(base,original)
        self.assertEqual(changed['options']['num_predict'],3072)
        self.assertEqual(changed['context_policy']['reserve_output_tokens'],3072)
        changed['options']['num_predict']=2048
        changed['context_policy']['reserve_output_tokens']=2048
        self.assertEqual(changed,original)
        for bad in (0,-1,True,1.5):
            with self.assertRaises(ValueError):effective_settings(base,bad)

    def test_manifest_schema_defaults_and_resume_budget_match(self):
        def cli(out,*extra):
            return subprocess.run([sys.executable,str(ROOT/'scripts/run_benchmark.py'),
                '--split','dev','--method','A1','--case','dev_ebgp_prefix_01','dev_ebgp_prefix_02',
                '--repeat','1','--input-mode','structured','--manifest-only','--out',str(out),*extra],
                cwd=ROOT,text=True,capture_output=True,timeout=30)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            for label,args in [('default',()),('control',('--output-budget','2048')),('treatment',('--output-budget','3072'))]:
                result=cli(root/label,*args);self.assertEqual(result.returncode,0,result.stderr)
            default=json.loads((root/'default/manifest.json').read_text())
            control=json.loads((root/'control/manifest.json').read_text())
            treatment=json.loads((root/'treatment/manifest.json').read_text())
            self.assertEqual(default,control)
            self.assertEqual(treatment['schema_version'],2)
            self.assertEqual(set(default),set(treatment))
            treatment['settings']['options']['num_predict']=2048
            treatment['settings']['context_policy']['reserve_output_tokens']=2048
            self.assertEqual(default,treatment)
            self.assertEqual(cli(root/'default','--resume').returncode,0)
            self.assertEqual(cli(root/'treatment','--resume','--output-budget','3072').returncode,0)
            result=cli(root/'treatment','--resume','--output-budget','2048')
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Resume manifest mismatch',result.stderr)
            result=cli(root/'invalid','--output-budget','0')
            self.assertNotEqual(result.returncode,0)
            self.assertFalse((root/'invalid').exists())

    def test_effective_cap_reaches_initial_and_all_repairs(self):
        class Guard:
            def measure(self,payload):
                return {'within_budget':True,'prompt_tokens':3,'reserved_output':payload['options']['num_predict']}
        class Client:
            def __init__(self):self.requests=[]
            def request(self,*args):return {'models':[{'name':'qwen','context_length':8192}]},0
            def chat_once(self,payload,timeout,path):
                self.requests.append(payload)
                response={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
                path.write_text(json.dumps(response));return response,1
        for budget in (2048,3072):
            settings=effective_settings(self.settings(),budget)
            _,_,public_request=model_request(ROOT,'dev_ebgp_prefix_02','dev','structured',settings)
            self.assertEqual(public_request['options']['num_predict'],budget)
            request={'model':'qwen','messages':[{'role':'user','content':'public'}],'options':settings['options']}
            with tempfile.TemporaryDirectory() as name:
                client=Client()
                result=trajectory('A1',request,['R1'],client,lambda *a:{'status':'fail','errors':[]},Path(name)/'run',context_guard=Guard())
                self.assertEqual(result['generation_calls'],6)
                self.assertEqual([p['options']['num_predict'] for p in client.requests],[budget]*6)
                for path in (Path(name)/'run').glob('round-*/request.json'):
                    self.assertEqual(json.loads(path.read_text())['options']['num_predict'],budget)

    def test_context_reserves_effective_cap_without_expanding_context(self):
        guard=ContextGuard(ROOT)
        payload={'messages':[],'options':{'num_ctx':8192,'num_predict':2048}}
        import hashlib
        key=hashlib.sha256(json.dumps({'messages':[]},ensure_ascii=False).encode()).hexdigest()
        guard.cache[key]={'prompt_tokens':5200}
        self.assertTrue(guard.measure(payload)['within_budget'])
        payload['options']['num_predict']=3072
        measured=guard.measure(payload)
        self.assertFalse(measured['within_budget'])
        self.assertEqual(measured['context_limit'],8192)
        self.assertEqual(measured['reserved_output'],3072)
