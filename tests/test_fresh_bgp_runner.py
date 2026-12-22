from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
import fresh_bgp_dev as s
from a1_intent_routing import bgp_patch_acceptance as a,bgp_object_transaction as atomic,bgp_plan

class FreshRunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
        self.ir={'version':'bgp-plan-v1','policies':[],'devices':[{'id':'R1','asn':65001,'originate':[],'peers':[]}]}
        self.patch={'version':atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R1','prefixes':['192.0.2.0/24']}]}
        self.model=s.verified.model.MODEL;self.digest=s.verified.model.MODEL_DIGEST;self.options=deepcopy(s.verified.model.OPTIONS)
        for cid in s.CASES:
            s.save(self.out/'initial'/cid/'payload.json',{'model':self.model,'options':self.options,'messages':[{'role':'system','content':'public initial'},{'role':'user','content':'public'}],'format':bgp_plan.schema({'R1'})})
        (self.out/'atomic-control-prompt.txt').write_text('control system')
        self.manifest={'cases':s.CASES,'model':self.model,'model_digest':self.digest,'options':self.options}
        self.payloads=[];self.grade_calls=0
    def client(self,outputs):
        iterator=iter(outputs)
        def chat(payload,timeout,path):
            self.payloads.append(deepcopy(payload));item=next(iterator);content=item if isinstance(item,str) else json.dumps(item)
            response={'done':True,'done_reason':'stop','prompt_eval_count':1,'eval_count':1,'message':{'content':content}}
            s.save(path,response);return response,.1
        return SimpleNamespace(chat_once=chat,request=lambda path:({'version':'0.40.16'} if path.endswith('version') else {'models':[{'name':self.model,'digest':self.digest,'context_length':12288}]},0))
    def fake_grade(self,statuses,tool='lab_ping_tester'):
        iterator=iter(statuses)
        def grade(cid,ir,d):
            self.grade_calls+=1;status=next(iterator);(d/'configs').mkdir()
            check={'device':'R1','property':'fixture.target','property_id':'fixture:target','expected':True,'observed':status=='pass','status':status,'evidence':[str(d/'result.json')]}
            report={'status':status,'reports':[{'tool':tool,'status':status,'checks':[check],'errors':[] if status=='pass' else [dict(check,tool=tool)]}],
                'errors':[] if status=='pass' else [dict(check,tool=tool)]}
            s.save(d/'result.json',report)
            quality='unavailable' if status=='environment_error' else 'verified'
            key=a.property_key(cid,tool,check)
            frame=a.seal({'scope':cid,'ir_sha256':a.ir_hash(ir),'grader_status':status,'full_pass':status=='pass','observations':{key:dict(check,tool=tool,quality=quality)},
                'blocked':[] if status!='environment_error' else ['fixture coverage'],'files':{str(d/'result.json'):a.sha(d/'result.json')},'result':str(d/'result.json')})
            return report,frame
        return grade
    def run_case(self,outputs,statuses,cid=None,tool='lab_ping_tester'):
        cid=cid or s.CASES[0];state={'calls_started':0,'cases':{},'restore':{'status':'pass'}}
        c={'records':[],'seen':[],'terminal':None,'parent_id':'fresh:'+cid,'parent_ir':None};state['cases'][cid]=c
        with patch.object(s,'OUT',self.out),patch.object(s,'check',return_value=self.manifest),patch.object(s,'CorrectedGuard',return_value=SimpleNamespace(measure=lambda p:{'within_budget':True,'prompt_tokens':1})),patch.object(s,'public_data',return_value=({},None,None,{'R1':'hostname R1\n'})),patch.object(s,'grade',side_effect=self.fake_grade(statuses,tool)):
            s.case_loop(cid,c,state,self.client(outputs),self.manifest)
        return c,state
    def test_round0_pass_is_initial_pass_no_patch(self):
        c,state=self.run_case([self.ir],['pass']);self.assertEqual(c['terminal'],'initial_pass');self.assertEqual(state['calls_started'],1);self.assertEqual(c['final_verdict'],'pass')
    def test_parse_failure_then_output_repair_counts_budget_no_calibration_parent(self):
        c,state=self.run_case(['{',self.ir],['pass'])
        self.assertEqual(state['calls_started'],2);self.assertEqual(c['terminal'],'output_repaired_pass')
        self.assertEqual([r['mode'] for r in c['records']],['full_ir','full_ir']);self.assertEqual(self.payloads[1]['messages'][-2]['content'],'{')
        self.assertEqual(c['bootstrap_round'],1);self.assertEqual(self.grade_calls,1)
    def test_fresh_fail_feedback_atomic_patch_fullpass_chain(self):
        c,state=self.run_case([self.ir,self.patch],['fail','pass'])
        self.assertEqual(c['terminal'],'repaired_pass');self.assertEqual(c['records'][0]['status'],'fail');self.assertEqual(c['records'][1]['status'],'pass')
        self.assertEqual(c['records'][1]['mode'],'atomic_patch');self.assertNotEqual(c['records'][1]['parent_before_sha256'],c['records'][1]['parent_after_sha256'])
        self.assertTrue(s.read(self.out/'summary.json')['cases'][0]['atomic_fail_feedback_fullpass'])
    def test_syntax_failed_parent_stays_own_ir_and_uses_atomic_repairs(self):
        c,_=self.run_case([self.ir,self.patch],['fail','pass'],tool='syntax_checker')
        self.assertEqual(c['terminal'],'repaired_pass');self.assertEqual(c['first_blocker']['tool'],'syntax_checker');self.assertEqual(self.payloads[1]['format'],atomic.schema({'R1'}))
    def test_conflicting_patches_all_count_retain_parent_and_stop_at6calls(self):
        duplicate={'version':atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R1','prefixes':[p]} for p in ('192.0.2.0/24','198.51.100.0/24')]}
        c,state=self.run_case([self.ir]+[duplicate]*5,['fail'])
        self.assertEqual(state['calls_started'],6);self.assertEqual(self.grade_calls,1);self.assertEqual(c['parent_sha256'],a.ir_hash(self.ir));self.assertEqual(c['terminal'],'repair_budget_exhausted')
        self.assertEqual(len(c['records']),6);self.assertTrue(all(r['mode']=='atomic_patch' for r in c['records'][1:]))
    def test_candidate_coverage_error_is_not_promoted_or_changed_to_fail(self):
        c,_=self.run_case([self.ir,self.patch],['fail','environment_error'])
        self.assertEqual(c['terminal'],'mandatory_evidence_blocked');self.assertEqual(c['parent_sha256'],a.ir_hash(self.ir));self.assertEqual(c['final_verdict'],'environment_error');self.assertEqual(c['parent_verdict'],'fail')
    def test_render_error_records_unrun_network_without_losing_valid_ir(self):
        d=self.out/'render-check';d.mkdir();s.save(d/'candidate-ir.json',self.ir)
        from a1_intent_routing.bgp_plan import PlanError
        with patch.object(s,'public_data',return_value=({},None,None,{'R1':'hostname R1\n'})),patch.object(s,'case_scope',return_value='fixture'),patch.object(s.atomic,'render',side_effect=PlanError('model representation not renderable')),patch.object(s,'evaluate') as evaluator:
            result,f=s.grade(s.CASES[0],self.ir,d)
        evaluator.assert_not_called();self.assertFalse(result['network_checks_run']);self.assertEqual(result['status'],'fail')
        self.assertTrue(a.verify_snapshot(f));self.assertFalse(f['full_pass']);self.assertTrue(any(o['property']=='pipeline.render' and o['status']=='fail' for o in f['observations'].values()))
        self.assertEqual(s.read(d/'candidate-ir.json'),self.ir)

    def test_root_case_order_clean_starts_and_12call_global_cap(self):
        state={'calls_started':0,'cases':{},'restore':{'status':'not_run'}};s.save(self.out/'state.json',state)
        duplicate={'version':atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R1','prefixes':[p]} for p in ('192.0.2.0/24','198.51.100.0/24')]}
        outputs=([self.ir]+[duplicate]*5)*2;client=self.client(outputs);logs=[]
        with patch.object(s,'OUT',self.out),patch.object(s,'check',return_value=self.manifest),patch.object(s.os,'geteuid',return_value=0),patch.object(s,'acquire'),patch.object(s.signal,'signal'),patch.object(s.subprocess,'run'),patch.object(s,'StreamingClient',return_value=client),patch.object(s,'CorrectedGuard',return_value=SimpleNamespace(measure=lambda p:{'within_budget':True,'prompt_tokens':1})),patch.object(s,'public_data',return_value=({},None,None,{'R1':'hostname R1\n'})),patch.object(s,'grade',side_effect=self.fake_grade(['fail','fail'])),patch.object(s,'clean',side_effect=lambda p:logs.append(str(p))):
            s.run();s.run(True)
        self.assertEqual(len(self.payloads),12);self.assertEqual(self.grade_calls,2)
        self.assertTrue(logs[0].endswith(s.CASES[0]+'-clean.log'));self.assertTrue(logs[1].endswith(s.CASES[1]+'-clean.log'));self.assertTrue(any(p.endswith('restore.log') for p in logs))
        self.assertEqual(s.read(self.out/'state.json')['calls_started'],12)

if __name__=='__main__':unittest.main()
