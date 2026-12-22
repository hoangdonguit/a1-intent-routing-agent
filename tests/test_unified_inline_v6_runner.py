from copy import deepcopy
import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import unified_dev_inline_v6 as runner
from a1_intent_routing import unified_bgp_inline_v6 as p
class ControllerTest(unittest.TestCase):
    def test_resume_parity_and_no_identical_grade_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);(out/'initial').mkdir();cid='dev_ebgp_prefix_01'
            plan={'version':p.WIRE_VERSION,'devices':[{'id':'R1','asn':65001,'originate':[],'peers':[]}]}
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
                patch.object(runner,'StreamingClient',return_value=client),patch.object(runner,'ContextGuard',return_value=guard),\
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

    def test_stream_interruption_keeps_E_and_does_not_retry_on_resume(self):
        from a1_intent_routing.ollama_client import LocalAPIError
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);(out/'initial').mkdir();cid='dev_ebgp_prefix_01'
            runner.save(out/'initial'/(cid+'.json'),{'model':p.MODEL,'options':p.OPTIONS,'messages':[]})
            client=SimpleNamespace(chat_once=SimpleNamespace())
            from unittest.mock import Mock
            client.chat_once=Mock(side_effect=LocalAPIError('operator stop'))
            guard=SimpleNamespace(measure=lambda x:{'within_budget':True,'prompt_tokens':1})
            state={'trajectories':{}};manifest={'cases':[{'case_id':cid}],'repeats':1,'methods':['B1']}
            with patch.object(runner,'OUT',out),patch.object(runner,'checked',return_value=manifest),patch.object(runner,'verify_model'),patch.object(runner,'StreamingClient',return_value=client),patch.object(runner,'ContextGuard',return_value=guard),patch.object(runner.common,'load_public',return_value=({'task_group':'ebgp_prefix'},None,None,{})):
                runner.trials(state,1);runner.trials(state,1)
            self.assertEqual(client.chat_once.call_count,1)
            t=state['trajectories'][cid+'--B1--0'];self.assertEqual(t['terminal'],'generation_interrupted')
            self.assertEqual(t['status'],'environment_error');self.assertNotIn('inflight',state)
            self.assertIsNone(t['records'][0]['metrics']['output_tokens'])

    def test_lock_rejection_does_not_restore_foreign_lab(self):
        with patch.object(sys,'argv',['runner','run']),patch.object(runner,'checked',return_value={}),\
            patch.object(runner.os,'geteuid',return_value=0),patch.object(runner,'acquire',side_effect=RuntimeError('busy')),\
            patch.object(runner,'restore') as restore:
            with self.assertRaisesRegex(RuntimeError,'busy'):runner.main()
            restore.assert_not_called()
