from copy import deepcopy
import json,unittest
from types import SimpleNamespace
from a1_intent_routing import unified_bgp_inline as p
from a1_intent_routing.bgp_plan import PlanError

class InlinePlanTest(unittest.TestCase):
    def setUp(self):
        self.wire={'version':p.WIRE_VERSION,'devices':[{'id':'R1','asn':65001,'originate':[],
          'peers':[{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,
          'import_policy':{'rules':[],'default':'permit'},
          'export_policy':{'rules':[{'prefix':'192.168.2.0/24','action':'deny'}],'default':'permit'}}]}]}
        self.base={'R1':'hostname R1\ninterface eth1\n ip address 10.0.0.1/30\nexit\n'}
    def test_roundtrip_preserves_order_and_defaults(self):
        self.wire['devices'][0]['peers'][0]['export_policy']['rules'].append({'prefix':'192.168.2.0/24','action':'permit'})
        original=deepcopy(self.wire);plan,configs=p.materialize(self.wire,self.base,self.base)
        self.assertEqual(p.view(plan),original);self.assertEqual(self.wire,original)
        self.assertTrue(configs['R1'].startswith(self.base['R1']))
        self.assertIn(' deny 10',configs['R1']);self.assertIn(' permit 20',configs['R1'])
    def test_wrong_network_decisions_not_fixed(self):
        node=self.wire['devices'][0];node['asn']=64599;node['originate']=['192.168.9.0/24']
        node['peers'][0]['remote_as']=64598;node['peers'][0]['address']='10.0.0.1'
        plan,configs=p.materialize(self.wire,self.base,self.base)
        self.assertEqual(p.view(plan),self.wire);self.assertIn('router bgp 64599',configs['R1'])
        self.assertIn('network 192.168.9.0/24',configs['R1'])
    def test_missing_peer_not_inferred(self):
        self.wire['devices'][0]['peers']=[]
        plan,configs=p.materialize(self.wire,self.base,self.base)
        self.assertEqual(plan['devices'][0]['peers'],[]);self.assertNotIn('neighbor ',configs['R1'])
    def test_prefix_reference_rejected_by_schema(self):
        self.wire['devices'][0]['peers'][0]['export_policy']='192.168.1.0/24'
        with self.assertRaises(PlanError):p.materialize(self.wire,self.base,self.base)
    def test_leak_and_inverted_action_are_preserved(self):
        for action in ('permit','deny'):
            self.wire['devices'][0]['peers'][0]['export_policy']['rules'][0]['action']=action
            plan,_=p.materialize(self.wire,self.base,self.base)
            self.assertEqual(p.view(plan),self.wire)
    def test_invalid_prefix_not_folded_away(self):
        self.wire['devices'][0]['peers'][0]['export_policy']={'rules':[{'prefix':'not-a-prefix','action':'permit'}],'default':'permit'}
        with self.assertRaises(PlanError):p.materialize(self.wire,self.base,self.base)
    def test_policy_has_no_unattached_reference_option(self):
        self.wire['devices'][0]['peers'][0]['export']='none'
        with self.assertRaises(PlanError):p.materialize(self.wire,self.base,self.base)
    def test_feedback_parity_and_full_plan_own_state(self):
        plan,_=p.materialize(self.wire,self.base,self.base)
        initial={'messages':[{'role':'user','content':'public'}],'format':p.schema(self.base),'options':p.OPTIONS}
        guard=SimpleNamespace(measure=lambda request:{'within_budget':True})
        result={'status':'fail','errors':[{'tool':'test','property':'route','observed':'bad'}]}
        a,_=p.repair_request(initial,'A1',plan,'',result,guard,self.base)
        b,_=p.repair_request(initial,'A2',plan,'',result,guard,self.base)
        self.assertEqual(a['format'],initial['format']);self.assertEqual(a['format'],b['format'])
        self.assertEqual(a['messages'][-1]['content'],'FAIL');self.assertEqual(json.loads(a['messages'][-2]['content']),self.wire)
        self.assertEqual(a['options'],b['options'])

if __name__=='__main__':unittest.main()
