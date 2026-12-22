"""A targeted dev repair must leave the already-passing sibling untouched."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import dev_bgp_saved_repair as repair

class Guard:
    def measure(self,payload):return {'within_budget':True}

class SavedRepairSelectionTests(unittest.TestCase):
    def fixture(self,root):
        cid='dev_ebgp_prefix_02';directory=root/cid;directory.mkdir();(directory/'candidate').mkdir()
        config=directory/'candidate/R1.conf';config.write_text('hostname R1\n')
        payload={'model':'fixture','options':{'num_ctx':12288,'num_predict':3072},'messages':[{'role':'system','content':'same initial prompt'},{'role':'user','content':'same public input'}]}
        repair.save(root/'plan.json',{'branches':[{'case_id':'dev_ebgp_prefix_01'}, {'case_id':cid,'routers':['R1'],'payload':payload}]})
        repair.save(directory/'request.json',payload)
        repair.save(directory/'raw-response.json',{'message':{'content':'{"configs":{"R1":"hostname R1\\n"}}'}})
        repair.save(directory/'record.json',{'request_sha256':repair.sha(directory/'request.json'),'candidate_sha256':{'R1.conf':repair.sha(config)},'evaluation':{'status':'fail','errors':[{'device':'R1','property':'prefix:fixture','expected':False,'observed':True,'evidence':[],'status':'fail','tool':'batfish_verifier'}]}})
        return cid,config,payload

    def test_only_requested_failure_is_read_and_initial_settings_preserved(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,_,payload=self.fixture(root)
            branches=repair.prepare(root,Guard(),[cid])
            self.assertEqual(len(branches),1)
            actual=branches[0]['payload']
            self.assertEqual(actual['messages'][:2],payload['messages'])
            self.assertEqual(actual['model'],payload['model'])
            self.assertEqual(actual['options'],payload['options'])
            self.assertEqual(json.loads(actual['messages'][-1]['content'])['errors'][0]['property'],'prefix:fixture')

    def test_candidate_drift_prevents_targeted_repair(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,config,_=self.fixture(root);config.write_text('changed\n')
            with self.assertRaises(AssertionError):repair.prepare(root,Guard(),[cid])

    def test_explicit_contract_changes_only_feedback_instruction(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,_,payload=self.fixture(root)
            old=repair.prepare(root,Guard(),[cid])[0]
            new=repair.prepare(root,Guard(),[cid],True)[0]
            self.assertEqual(old['payload']['messages'][:-1],new['payload']['messages'][:-1])
            a=json.loads(old['payload']['messages'][-1]['content'])
            b=json.loads(new['payload']['messages'][-1]['content'])
            self.assertIn('Revise',b.pop('instruction'))
            self.assertEqual(a,b)
            self.assertEqual(new['payload']['options'],payload['options'])
            self.assertEqual(new['feedback_selection']['contract'],'explicit-repair-v2')

    def test_fresh_regeneration_keeps_public_input_errors_options_without_failed_assistant(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,_,payload=self.fixture(root)
            old=repair.prepare(root,Guard(),[cid])[0]
            new=repair.prepare(root,Guard(),[cid],fresh_from_intent=True)[0]
            actual=new['payload']
            self.assertEqual(actual['messages'][:2],payload['messages'])
            self.assertEqual([m['role'] for m in actual['messages']],['system','user','user'])
            self.assertEqual(json.loads(actual['messages'][-1]['content'])['errors'],json.loads(old['payload']['messages'][-1]['content'])['errors'])
            self.assertEqual(actual['options'],payload['options'])
            self.assertEqual(new['feedback_selection']['contract'],'fresh-intent-with-calibrated-errors-v1')

    def test_rechecked_feedback_requires_exact_saved_candidate(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,_,_=self.fixture(root)
            evidence=root/'real-command.json';evidence.write_text('{}\n')
            result=root/'rechecked-result.json'
            repair.save(result,{'status':'fail','reports':[],'errors':[{'device':'R1','property':'vtysh_parser','expected':'FRR syntax','observed':{'context_hint':'real context error'},'evidence':[str(evidence)],'status':'fail','tool':'syntax_checker'}]})
            record=repair.read(root/cid/'record.json');manifest=root/'feedback-manifest.json'
            data={'source_sha256':{str(evidence):repair.sha(evidence)},'entries':{cid:{'candidate_sha256':record['candidate_sha256'],'result':str(result)}}}
            repair.save(manifest,data)
            branch=repair.prepare(root,Guard(),[cid],rechecked_feedback=manifest)[0]
            self.assertEqual(json.loads(branch['payload']['messages'][-1]['content'])['errors'][0]['property'],'vtysh_parser')
            self.assertEqual(branch['feedback_evidence']['sha256'],repair.sha(result))
            data['entries'][cid]['candidate_sha256']={'R1.conf':'wrong'};repair.save(manifest,data)
            with self.assertRaisesRegex(ValueError,'does not match'):
                repair.prepare(root,Guard(),[cid],rechecked_feedback=manifest)

    def test_second_repair_keeps_initial_plus_latest_not_entire_history(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);cid,_,initial=self.fixture(root)
            request=repair.read(root/cid/'request.json')
            request['messages'] += [{'role':'assistant','content':'old failed assistant'}, {'role':'user','content':'old feedback'}]
            repair.save(root/cid/'request.json',request)
            record=repair.read(root/cid/'record.json');record['request_sha256']=repair.sha(root/cid/'request.json');repair.save(root/cid/'record.json',record)
            plan=repair.read(root/'plan.json');plan['branches'][1].update(payload=request,repair_index=1);repair.save(root/'plan.json',plan)
            branch=repair.prepare(root,Guard(),[cid])[0]
            self.assertEqual(branch['repair_index'],2)
            self.assertEqual(branch['payload']['messages'][:2],initial['messages'])
            self.assertEqual(len(branch['payload']['messages']),4)
            self.assertNotIn('old failed assistant',str(branch['payload']))
            plan['branches'][1]['repair_index']=5;repair.save(root/'plan.json',plan)
            with self.assertRaisesRegex(ValueError,'Maximum five'):
                repair.prepare(root,Guard(),[cid])

    def test_settings_inherit_only_from_unchanged_parent_plan(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);parent=root/'initial';parent.mkdir();child=root/'repair';child.mkdir()
            settings={'endpoint':'http://127.0.0.1:11434','generation_timeout_seconds':900}
            repair.save(parent/'plan.json',{'settings':settings})
            repair.save(child/'plan.json',{'source':str(parent),'source_plan_sha256':repair.sha(parent/'plan.json')})
            self.assertEqual(repair.source_settings(child),settings)
            repair.save(parent/'plan.json',{'settings':{'endpoint':'changed'}})
            with self.assertRaisesRegex(ValueError,'ancestry drift'):
                repair.source_settings(child)
