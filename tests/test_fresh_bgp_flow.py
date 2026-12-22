from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json,sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
import fresh_bgp_dev as runner
from a1_intent_routing import fresh_bgp_flow as flow,bgp_plan

class FreshFlowTest(unittest.TestCase):
    def test_fresh_payload_does_not_read_or_include_calibration_answers(self):
        original=Path.read_text
        def public_only(path,*args,**kwargs):
            if path.name=='oracle.json' or 'reference' in path.parts or 'solution' in path.parts or 'calibration' in path.parts or 'patch-contract-study' in str(path):raise AssertionError('Answer-side read: '+str(path))
            return original(path,*args,**kwargs)
        settings={'model':'test-model','options':{'num_ctx':12288,'num_predict':1536},'think':False,'keep_alive':'30m'}
        with patch.object(Path,'read_text',public_only):
            for cid in runner.CASES:
                public=runner.verified.legacy.initial(cid)
                payload=flow.initial_request(public,settings,'generic complete IR',runner.public_data(cid)[3])
                self.assertEqual(len(payload['messages']),2);self.assertNotIn('parent_ir',json.dumps(payload))
                self.assertEqual(payload['options'],settings['options']);self.assertEqual(payload['model'],'test-model')
    def test_invalid_parse_schema_and_reference_never_become_parent(self):
        samples=['{','[]',json.dumps({'version':'bgp-plan-v1','policies':[],'devices':[{'id':'R1','asn':65001,'originate':[],
            'peers':[{'id':'x','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'missing','export':'missing'}]}]})]
        for raw in samples:
            with self.assertRaises(bgp_plan.PlanError):flow.parse_initial({'done':True,'done_reason':'stop','message':{'content':raw}},{'R1'})
    def test_truncated_output_repair_keeps_latest_raw_and_full_schema(self):
        initial={'messages':[{'role':'user','content':'PUBLIC'}],'format':bgp_plan.schema({'R1'}),'options':{'num_predict':1536}}
        result={'status':'fail','errors':[{'tool':'output_validator','property':'output_contract','observed':'Incomplete'}]}
        payload,_=flow.output_repair_request(initial,'{truncated',result,SimpleNamespace(measure=lambda x:{'within_budget':True}))
        self.assertEqual(payload['messages'][-2]['content'],'{truncated');self.assertEqual(payload['format'],initial['format']);self.assertEqual(payload['options'],initial['options'])
    def test_full_ir_is_model_output_without_inferred_peers_or_origins(self):
        ir={'version':'bgp-plan-v1','policies':[],'devices':[{'id':'R1','asn':64599,'originate':[],'peers':[]}]}
        parsed=flow.parse_initial({'done':True,'done_reason':'stop','message':{'content':json.dumps(ir)}},{'R1'})
        self.assertEqual(parsed,ir)
    def test_target_ids_exclude_unknown_and_keep_tool_scope(self):
        f={'observations':{'native':{'status':'fail','quality':'verified'},'coverage':{'status':'environment_error','quality':'coverage_or_infrastructure'}}}
        self.assertEqual(flow.target_keys(f),['native'])

    def test_config_coverage_and_infrastructure_are_not_confused(self):
        known={'reports':[{'tool':'batfish_verifier','status':'environment_error','checks':[{'status':'environment_error','property':'bgp_origination_coverage'}]}]}
        self.assertFalse(flow.infrastructure_blocked(known))
        for tool in ('syntax_checker','lab_ping_tester','bgp_export_tester'):
            self.assertTrue(flow.infrastructure_blocked({'reports':[{'tool':tool,'status':'environment_error'}]}))
        self.assertTrue(flow.infrastructure_blocked({'reports':[{'tool':'batfish_verifier','status':'environment_error','checks':[{'status':'environment_error','property':'batfish_environment'}]}]}))

if __name__=='__main__':unittest.main()
