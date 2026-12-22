"""Versioned prompt and A1 trajectory contracts; no live model/lab calls."""
from pathlib import Path
import json,hashlib,re,subprocess,sys,tempfile,unittest
from a1_intent_routing.benchmark import model_request,select_prompt
from a1_intent_routing.agent import trajectory

ROOT=Path(__file__).resolve().parents[1]
VERSIONS=('frr-system-v1','frr-system-v2-ebgp-syntax','frr-system-v3-positive-grammar','frr-system-v4-explicit-policy')

class PromptVariantTests(unittest.TestCase):
    def settings(self):return json.loads((ROOT/'configs/experiment-v2.json').read_text())

    def test_prompt_is_one_appended_block_without_case_identifiers(self):
        old,old_meta,catalog=select_prompt(ROOT)
        new,new_meta,_=select_prompt(ROOT,VERSIONS[1])
        self.assertEqual(old_meta['version'],VERSIONS[0])
        self.assertTrue(new.startswith(old+'\n\nFRR 10.7.1 eBGP syntax guidance:'))
        block=new[len(old):]
        self.assertIsNone(re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b',block))
        self.assertIsNone(re.search(r'\b\d{4,}\b|dev_|\b[RH]\d+\b',block))
        self.assertNotIn('oracle',block.lower())
        self.assertEqual(old_meta['sha256'],'761babde30e5a758987c5f7421d094e00abebc3aec624079b01a14d2cba781dc')
        self.assertEqual(new_meta['sha256'],hashlib.sha256(new.encode()).hexdigest())
        self.assertEqual(set(catalog),set(VERSIONS))
        for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
            _,_,default=model_request(ROOT,cid,'dev','structured',self.settings())
            _,_,control=model_request(ROOT,cid,'dev','structured',self.settings(),system_prompt=old)
            _,_,treatment=model_request(ROOT,cid,'dev','structured',self.settings(),system_prompt=new)
            self.assertEqual(default,control)
            treatment['messages'][0]['content']=old
            self.assertEqual(control,treatment)

    def test_initial_and_all_repairs_keep_selected_prompt_and_binary_feedback(self):
        class Guard:
            def measure(self,p):return {'within_budget':True,'prompt_tokens':3}
        class Client:
            def __init__(self):self.payloads=[]
            def request(self,*args):return {'models':[{'name':'qwen','context_length':8192}]},0
            def chat_once(self,payload,timeout,path):
                self.payloads.append(payload)
                r={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
                path.write_text(json.dumps(r));return r,1
        payloads=[]
        for version in VERSIONS:
            text,_,_=select_prompt(ROOT,version)
            with tempfile.TemporaryDirectory() as name:
                client=Client()
                req={'model':'qwen','messages':[{'role':'system','content':text},{'role':'user','content':'same public input'}],'options':{'num_ctx':8192,'num_predict':2048}}
                result=trajectory('A1',req,['R1'],client,lambda *x:{'status':'fail','errors':[]},Path(name)/'run',context_guard=Guard())
                self.assertEqual(result['generation_calls'],6)
                self.assertTrue(all(p['messages'][0]['content']==text for p in client.payloads))
                for p in client.payloads[1:]:self.assertEqual(p['messages'][-1],{'role':'user','content':'FAIL'})
                payloads.append(client.payloads)
        for variants in zip(*payloads):
            control=variants[0]
            for treatment in variants[1:]:
                treatment['messages'][0]['content']=control['messages'][0]['content']
                self.assertEqual(control,treatment)

    def test_manifest_tracks_both_hashes_and_resume_rejects_different_prompt(self):
        def cli(out,*extra):
            return subprocess.run([sys.executable,str(ROOT/'scripts/run_benchmark.py'),'--split','dev','--method','A1','--case','dev_ebgp_prefix_01','dev_ebgp_prefix_02','--repeat','1','--input-mode','structured','--output-budget','2048','--manifest-only','--out',str(out),*extra],cwd=ROOT,text=True,capture_output=True,timeout=30)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            for label,args in [('default',()),('control',('--prompt-version',VERSIONS[0])),('treatment',('--prompt-version',VERSIONS[1]))]:
                result=cli(root/label,*args);self.assertEqual(result.returncode,0,result.stderr)
            a=json.loads((root/'default/manifest.json').read_text());b=json.loads((root/'control/manifest.json').read_text());c=json.loads((root/'treatment/manifest.json').read_text())
            self.assertEqual(a,b);self.assertEqual(a['schema_version'],2)
            self.assertEqual(a['prompt_variants'],c['prompt_variants'])
            self.assertEqual(c['prompt_hash'],c['prompt_selection']['sha256'])
            c['prompt_hash']=a['prompt_hash'];c['prompt_selection']=a['prompt_selection']
            self.assertEqual(a,c)
            self.assertEqual(cli(root/'treatment','--resume','--prompt-version',VERSIONS[1]).returncode,0)
            mismatch=cli(root/'treatment','--resume','--prompt-version',VERSIONS[0])
            self.assertNotEqual(mismatch.returncode,0);self.assertIn('Resume manifest mismatch',mismatch.stderr)

    def test_unverified_prompt_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'prompts').mkdir();(root/'prompts/p.txt').write_text('tampered')
            catalog={'variants':{'x':{'version':'x','path':'prompts/p.txt','sha256':'0'*64}}}
            (root/'prompts/variants.json').write_text(json.dumps(catalog))
            with self.assertRaisesRegex(ValueError,'Prompt hash mismatch'):select_prompt(root,'x')
