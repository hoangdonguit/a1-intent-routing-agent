from copy import deepcopy
import json
from pathlib import Path
import sys,tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import unified_dev as runner
from a1_intent_routing import unified_bgp as p


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.plan={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':[],
            'peers':[{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'P','export':'P'}]}],
            'policies':[{'id':'P','rules':[],'default':'deny'}]}
        self.initial={'messages':[{'role':'user','content':'public'}],'options':p.OPTIONS}
        self.result={'status':'fail','errors':[{'tool':'bgp_public_precheck','property':'all_export_blocked:192.168.1.0/24','expected':'some export must permit'}]}
        self.guard=SimpleNamespace(measure=lambda request:{'prompt_tokens':1,'within_budget':True})

    def test_generating_initial_never_reads_oracle_or_reference(self):
        original=Path.read_text
        def check(path,*args,**kwargs):
            if path.name=='oracle.json' or 'reference' in path.parts or 'solution' in path.parts:
                raise AssertionError('Private input read: '+str(path))
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',check):request=p.initial(ROOT,'dev_ebgp_prefix_02',runner.settings())
        body=json.loads(request['messages'][1]['content'])
        self.assertNotIn('policies',body);self.assertNotIn('current_plan',body)
        self.assertEqual(request['model'],p.MODEL)

    def test_a1_only_fail_and_same_schema_as_a2(self):
        a,_=p.repair_request(self.initial,'A1',self.plan,'own',dict(self.result,secret='SECRET'),self.guard,{'R1'})
        b,_=p.repair_request(self.initial,'A2',self.plan,'own',self.result,self.guard,{'R1'})
        self.assertEqual(a['messages'][-1],{'role':'user','content':'FAIL'})
        self.assertNotIn('SECRET',json.dumps(a));self.assertEqual(a['format'],b['format'])
        self.assertEqual(a['options'],b['options'])
        self.assertEqual(len(a['format']['oneOf']),3)

    def test_default_branch_located_without_selecting_replacement(self):
        groups=p.feedback_groups(self.result,self.plan)
        location=groups[0]['locations'][0]
        self.assertEqual(location['policy_id'],'P');self.assertEqual(location['field'],'default')
        self.assertEqual(location['observed_action'],'deny')
        self.assertNotIn('replacement',location)

    def test_full_plan_can_change_wrong_asn_not_corrected_by_client(self):
        bad=deepcopy(self.plan);bad['devices'][0]['asn']=64599
        candidate,_=p.materialize({'kind':'plan','plan':bad},{'R1'},{'R1':'hostname R1\n'},self.plan,True)
        self.assertEqual(candidate['devices'][0]['asn'],64599)

    def test_policy_branch_does_not_infer_unknown_id(self):
        with self.assertRaises(ValueError):p.materialize({'kind':'policy','policy':{'id':'unknown','default':'permit','rules':[]}},
            {'R1'},{'R1':'hostname R1\n'},self.plan,True)

    def test_stop_budget_and_b1_one_call(self):
        self.assertEqual(p.stop('B1',0,{'status':'fail'},False),'one_pass_complete')
        self.assertEqual(p.stop('A2',1,{'status':'fail'},True),'stagnated')
        self.assertEqual(p.stop('A2',5,{'status':'fail'},False),'budget_exhausted')
        self.assertIsNone(p.stop('A2',1,{'status':'environment_error','repairable_coverage':True},False))


class ControllerTest(unittest.TestCase):
    def test_resume_parity_and_no_identical_grade_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);(out/'initial').mkdir();cid='dev_ebgp_prefix_01'
            plan={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':[],'peers':[]}],'policies':[]}
            initial={'model':p.MODEL,'options':p.OPTIONS,'messages':[{'role':'user','content':'public'}]}
            runner.save(out/'initial'/(cid+'.json'),initial)
            payloads=[]
            def chat(payload,timeout,path):
                payloads.append(deepcopy(payload));wire={'kind':'plan','plan':plan} if 'oneOf' in payload.get('format',{}) else plan
                response={'done':True,'done_reason':'stop','prompt_eval_count':1,'eval_count':1,'message':{'content':json.dumps(wire)}}
                runner.save(path,response);return response,.1
            client=SimpleNamespace(chat_once=chat,request=lambda *args:({'models':[{'digest':p.MODEL_DIGEST,'context_length':12288}]},0))
            guard=SimpleNamespace(measure=lambda request:{'within_budget':True,'prompt_tokens':1})
            state={'trajectories':{}}
            failed={'status':'fail','reports':[],'errors':[{'tool':'fixture','property':'failed','observed':'DETAIL'}]}
            manifest={'cases':[{'case_id':cid}],'repeats':1,'methods':['B1','A1','A2']}
            with patch.object(runner,'OUT',out),patch.object(runner,'checked',return_value=manifest),patch.object(runner,'verify_model'),\
                patch.object(runner,'OllamaClient',return_value=client),patch.object(runner,'ContextGuard',return_value=guard),\
                patch.object(runner.common,'load_public',return_value=({'task_group':'ebgp_prefix'},None,None,{'R1':'hostname R1\n'})),\
                patch.object(runner,'evaluate',return_value=failed) as evaluate:
                runner.trials(state,2);self.assertEqual(len(payloads),2)
                runner.trials(state,3)
                self.assertEqual(evaluate.call_count,3)
            self.assertEqual(payloads[0],payloads[1]);self.assertEqual(payloads[0],payloads[3])
            self.assertEqual(payloads[2]['messages'][-1]['content'],'FAIL')
            self.assertNotEqual(payloads[4]['messages'][-1]['content'],'FAIL')
            self.assertEqual(state['trajectories'][cid+'--A1--0']['terminal'],'stagnated')
            self.assertEqual(len(state['trajectories'][cid+'--B1--0']['records']),1)
            self.assertNotIn('inflight',state)

    def test_lock_rejection_does_not_restore_foreign_lab(self):
        with patch.object(sys,'argv',['runner','run']),patch.object(runner,'checked',return_value={}),\
            patch.object(runner.os,'geteuid',return_value=0),patch.object(runner,'acquire',side_effect=RuntimeError('busy')),\
            patch.object(runner,'restore') as restore:
            with self.assertRaisesRegex(RuntimeError,'busy'):runner.main()
            restore.assert_not_called()
