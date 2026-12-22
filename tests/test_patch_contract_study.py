from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import sys,json,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
import patch_contract_study as s
from a1_intent_routing import bgp_patch_acceptance as a

class StudyContractTest(unittest.TestCase):
    def test_payload_only_public_parent_observations_and_same_setup(self):
        parent=s.read(s.PARENT/'ir.json');frame=s.capture(s.PARENT/'ir.json',s.PARENT/'configs',s.PARENT/'evaluation/result.json');before=deepcopy(parent)
        original=Path.read_text
        def safe(path,*args,**kwargs):
            if path.name=='oracle.json' or 'reference' in path.parts or 'solution' in path.parts or 'controls' in path.parts or str(s.SUCCESS) in str(path):
                raise AssertionError('Answer-side read while building request: '+str(path))
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',safe):
            control,cb,cc=s.build_request(parent,frame,'control');treatment,tb,tc=s.build_request(parent,frame,'treatment')
        self.assertEqual(control['messages'][:-1],treatment['messages'][:-1]);self.assertEqual(control['options'],treatment['options']);self.assertEqual(control['format'],treatment['format'])
        self.assertEqual(cb,tb);self.assertEqual(parent,before);self.assertTrue(cc['within_budget'] and tc['within_budget'])
        body=json.loads(treatment['messages'][-1]['content'])
        self.assertTrue(body['counterexample']['property'].startswith('advertised:'));self.assertEqual(body['counterexample']['device'],'R4')
        self.assertEqual(body['must_preserve']['property_id'],'traffic:0:reachability')
    def test_atomic_validation_failure_counts_each_call_and_keeps_parent(self):
        self.check_rejected_loop('conflict')

    def test_noop_saved_and_retry_starts_from_same_parent(self):
        self.check_rejected_loop('noop')

    def check_rejected_loop(self,kind):
        # Real controller loop with mocked external tools. Four actual client calls
        # all propose conflicting writes; none reaches renderer/evaluator.
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);s.save(out/'state.json',{'calibration':{'positive':{'assertion_pass':True},'deny-all':{'assertion_pass':True}},'branches':{},'calls_started':0,'restore':{'status':'pass'}})
            ir=s.read(s.PARENT/'ir.json');frame=s.capture(s.PARENT/'ir.json',s.PARENT/'configs',s.PARENT/'evaluation/result.json');s.save(out/'parent-frame.json',frame)
            req,binding,ctx=s.build_request(ir,frame,'control')
            wire={'version':a.atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R4','prefixes':[p]} for p in ('192.168.1.0/24','192.168.3.0/24')]}
            if kind=='noop':wire['actions']=[]
            calls=[]
            def chat(payload,timeout,path):
                calls.append(deepcopy(payload));response={'done_reason':'stop','prompt_eval_count':ctx['prompt_tokens'],'message':{'content':json.dumps(wire)}}
                s.save(path,response);return response,.1
            client=SimpleNamespace(chat_once=chat,request=lambda path:({'version':'0.40.16'} if path.endswith('version') else {'models':[{'name':s.model.MODEL,'digest':s.model.MODEL_DIGEST,'context_length':12288}]},0))
            guard=SimpleNamespace(measure=lambda payload:ctx)
            manifest={'branches':['control','treatment'],'max_calls':4,'parent_sha256':a.ir_hash(ir)}
            def restore(session,state):state['restore']={'status':'pass'};s.save(out/'state.json',state)
            with patch.object(s,'OUT',out),patch.object(s,'check',return_value=manifest),patch.object(s.os,'geteuid',return_value=0),patch.object(s,'acquire'),patch.object(s.subprocess,'run'),patch.object(s.signal,'signal'),patch.object(s,'StreamingClient',return_value=client),patch.object(s,'CorrectedGuard',return_value=guard),patch.object(s,'evaluate') as evaluator,patch.object(s.legacy,'restore',side_effect=restore):
                s.run();s.run()  # terminal branches do not regenerate on resume
            self.assertEqual(len(calls),4);evaluator.assert_not_called()
            state=s.read(out/'state.json');self.assertNotIn('inflight',state)
            for branch in state['branches'].values():
                self.assertEqual(a.ir_hash(s.read(branch['parent_ir'])),a.ir_hash(ir))
                self.assertEqual(len(branch['records']),2)
                self.assertTrue(all(row['reason']==('codec_rejected' if kind=='conflict' else 'no_op') for row in branch['records']))
            self.assertIn('last_rejected_attempt',json.loads(calls[1]['messages'][-1]['content']))
            self.assertEqual(s.read(out/'summary.json')['write_conflict_blocked'],4 if kind=='conflict' else 0)
            if kind=='noop':
                for branch in ('control','treatment'):
                    for index in (0,1):
                        self.assertTrue((out/'trials'/branch/str(index)/'candidate-ir.json').exists())
                        self.assertEqual(s.read(out/'trials'/branch/str(index)/'binding.json')['parent_sha256'],a.ir_hash(ir))

    def test_evaluated_regression_retains_parent_and_next_identical_candidate_is_cycle(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);ir=s.read(s.PARENT/'ir.json');before=s.capture(s.PARENT/'ir.json',s.PARENT/'configs',s.PARENT/'evaluation/result.json')
            s.save(out/'parent-frame.json',before);s.save(out/'state.json',{'calibration':{'positive':{'assertion_pass':True},'deny-all':{'assertion_pass':True}},'branches':{},'calls_started':0,'restore':{'status':'pass'}})
            _,_,ctx=s.build_request(ir,before,'control')
            wire={'version':a.atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R4','prefixes':['192.168.2.0/24','192.168.1.0/24']}]}
            payloads=[]
            def chat(payload,timeout,path):
                payloads.append(deepcopy(payload));v={'done_reason':'stop','prompt_eval_count':ctx['prompt_tokens'],'message':{'content':json.dumps(wire)}};s.save(path,v);return v,.1
            client=SimpleNamespace(chat_once=chat,request=lambda path:({'version':'0.40.16'} if path.endswith('version') else {'models':[{'name':s.model.MODEL,'digest':s.model.MODEL_DIGEST,'context_length':12288}]},0))
            def evaluate(root,cid,configs,target):s.save(target/'result.json',{'status':'fail'});return {'status':'fail'}
            def frame(candidate,*args):return a.seal(dict(before,ir_sha256=a.ir_hash(candidate)))
            def restore(session,state):state['restore']={'status':'pass'};s.save(out/'state.json',state)
            decision={'decision':'reject','promote':False,'reason':'regression','regressions':['fixture-flow'],'target_progress':['fixture-target'],'insufficient':[],'full_pass':False}
            with patch.object(s,'OUT',out),patch.object(s,'check',return_value={'branches':['control','treatment'],'max_calls':4,'parent_sha256':a.ir_hash(ir)}),patch.object(s.os,'geteuid',return_value=0),patch.object(s,'acquire'),patch.object(s.subprocess,'run'),patch.object(s.signal,'signal'),patch.object(s,'StreamingClient',return_value=client),patch.object(s,'CorrectedGuard',return_value=SimpleNamespace(measure=lambda x:ctx)),patch.object(s,'evaluate',side_effect=evaluate) as evaluator,patch.object(s,'frame',side_effect=frame),patch.object(s.admission,'decide',return_value=decision),patch.object(s.legacy,'restore',side_effect=restore):
                s.run()
            self.assertEqual(len(payloads),4);self.assertEqual(evaluator.call_count,2)
            for b in s.read(out/'state.json')['branches'].values():
                self.assertEqual([r['reason'] for r in b['records']],['regression','cycle'])
                self.assertEqual(a.ir_hash(s.read(b['parent_ir'])),a.ir_hash(ir))
            for i in (1,3):
                assistant=json.loads(payloads[i]['messages'][-2]['content'])
                self.assertEqual(assistant['parent_sha256'],a.ir_hash(ir))
                self.assertIn('last_rejected_attempt',json.loads(payloads[i]['messages'][-1]['content']))

    def test_failed_calibration_cannot_be_skipped_on_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);s.save(out/'state.json',{'calibration':{'positive':{'assertion_pass':False}},'branches':{},'calls_started':0,'restore':{'status':'pass'}})
            def restore(session,state):state['restore']={'status':'pass'};s.save(out/'state.json',state)
            with patch.object(s,'OUT',out),patch.object(s,'check',return_value={}),patch.object(s.os,'geteuid',return_value=0),patch.object(s,'acquire'),patch.object(s.subprocess,'run'),patch.object(s.signal,'signal'),patch.object(s,'StreamingClient') as client,patch.object(s.legacy,'restore',side_effect=restore):
                with self.assertRaisesRegex(RuntimeError,'calibration failed'):s.run()
            client.assert_not_called();self.assertEqual(s.read(out/'state.json')['calls_started'],0)

if __name__=='__main__':unittest.main()
