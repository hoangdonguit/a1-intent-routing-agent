from copy import deepcopy
from types import SimpleNamespace
import json,unittest
from a1_intent_routing import unified_bgp_inline_v4 as p
from a1_intent_routing import unified_bgp_inline as old

class InlineV4Test(unittest.TestCase):
    def setUp(self):
        self.wire={'version':p.WIRE_VERSION,'devices':[{'id':'R1','asn':65001,'originate':[],
          'peers':[{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,
          'import_policy':{'rules':[{'prefix':'192.168.1.0/24','action':'deny'}],'default':'deny'},
          'export_policy':{'rules':[],'default':'permit'}}]}]}
        self.plan=p.lower(self.wire,{'R1'})
        self.result={'status':'fail','errors':[{'tool':'bgp_public_precheck','device':'R1',
            'property':'all_local_imports_blocked:192.168.1.0/24','observed':{'permitting_peer_ids':[]}}]}
    def test_codec_and_budget_are_explicit(self):
        self.assertIs(p.materialize,old.materialize);self.assertIs(p.schema,old.schema)
        self.assertEqual(old.OPTIONS['num_predict'],3072);self.assertEqual(p.OPTIONS['num_predict'],4096)
        self.assertEqual(p.MODEL_DIGEST,old.MODEL_DIGEST)
    def test_first_matching_rule_path(self):
        before=deepcopy(self.plan);self.wire['devices'][0]['peers'][0]['import_policy']['rules'].append({'prefix':'192.168.1.0/24','action':'permit'})
        plan=p.lower(self.wire,{'R1'});loc=p.feedback_groups(self.result,plan)[0]['locations'][0]
        self.assertEqual(loc['path'],'$.devices.0.peers.0.import_policy.rules.0.action')
        self.assertEqual(loc['observed_action'],'deny');self.assertNotIn('replacement',loc)
        self.assertEqual(self.plan,before)
    def test_default_and_inactive_peer(self):
        self.result['errors'][0]['property']='all_local_imports_blocked:192.168.3.0/24'
        loc=p.feedback_groups(self.result,self.plan)[0]['locations'][0]
        self.assertTrue(loc['path'].endswith('.default'))
        self.plan['devices'][0]['peers'][0]['ipv4']=False
        self.assertEqual(p.feedback_groups(self.result,self.plan)[0]['locations'],[])
    def test_a1_still_literal_fail(self):
        initial={'messages':[{'role':'user','content':'public'}],'format':p.schema({'R1'}),'options':p.OPTIONS}
        guard=SimpleNamespace(measure=lambda x:{'within_budget':True})
        a,_=p.repair_request(initial,'A1',self.plan,'',self.result,guard,{'R1'})
        b,_=p.repair_request(initial,'A2',self.plan,'',self.result,guard,{'R1'})
        self.assertEqual(a['messages'][-1]['content'],'FAIL');self.assertEqual(a['format'],b['format'])
        self.assertEqual(a['options'],b['options']);self.assertIn('locations',json.loads(b['messages'][-1]['content'])['findings'][0])

if __name__=='__main__':unittest.main()
