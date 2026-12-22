"""Located feedback contracts; saved outputs are optional local audit fixtures."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from a1_intent_routing import unified_bgp_v2 as p
from a1_intent_routing.bgp_plan import PlanError

class LocatedErrorTest(unittest.TestCase):
    def setUp(self):
        self.plan={'version':'bgp-plan-v1','policies':[{'id':'Policy','rules':[],'default':'deny'}],
          'devices':[{'id':'R1','asn':65001,'originate':[], 'peers':[]},
                     {'id':'R2','asn':65002,'originate':[], 'peers':[{'id':'P','address':'10.0.0.1','remote_as':65001,'ipv4':True,'import':'Policy','export':'192.168.1.0/24'}]}]}
        self.guard=SimpleNamespace(measure=lambda request:{'prompt_tokens':1,'within_budget':True})
        self.initial={'messages':[{'role':'user','content':'public'}],'options':p.OPTIONS}

    def test_local_compiler_index_is_not_global_index(self):
        before=deepcopy(self.plan)
        rows=p.validation_errors(PlanError('Undefined policy ID','$.devices.0.peers.0.export'),self.plan)
        self.assertEqual(rows[0]['device'],'R2')
        self.assertEqual(rows[0]['path'],'$.devices.1.peers.0.export')
        self.assertEqual(rows[0]['observed'],'192.168.1.0/24')
        self.assertEqual(rows[0]['expected']['declared_policy_ids'],['Policy'])
        self.assertEqual(self.plan,before)
        with self.assertRaises(PlanError):p.materialize(self.plan,{'R1','R2'},{'R1':'hostname R1\n','R2':'hostname R2\n'})

    def test_a1_has_no_diagnostic_a2_receives_location(self):
        errors=p.validation_errors(PlanError('Undefined policy ID'),{'kind':'plan','plan':self.plan})
        result={'status':'fail','errors':errors}
        a,_=p.repair_request(self.initial,'A1',None,json.dumps(self.plan),result,self.guard,{'R1','R2'})
        b,_=p.repair_request(self.initial,'A2',None,json.dumps(self.plan),result,self.guard,{'R1','R2'})
        self.assertEqual(a['messages'][-1]['content'],'FAIL')
        self.assertEqual(a['format'],b['format']);self.assertEqual(a['options'],b['options'])
        finding=json.loads(b['messages'][-1]['content'])['findings'][0]
        self.assertEqual(finding['path'],'$.devices.1.peers.0.export')
        self.assertEqual(finding['peer_id'],'P');self.assertNotIn('replacement',finding)

    def test_none_is_unattached_not_undefined(self):
        self.plan['devices'][1]['peers'][0]['export']='none'
        errors=p.validation_errors(PlanError('another error','$.policies'),self.plan)
        self.assertEqual(errors[0]['property'],'output_contract')
        self.assertEqual(errors[0]['path'],'$.policies')

    def test_malformed_schema_does_not_crash_diagnostics(self):
        for wire in (None,[],{'devices':[1,{'peers':[None]}],'policies':[]}):
            self.assertEqual(p.validation_errors(ValueError('invalid'),wire)[0]['observed'],'invalid')

    def test_fixed_policy_is_model_decision_and_wrong_asn_is_preserved(self):
        self.plan['devices'][1]['peers'][0]['export']='Policy'
        self.plan['devices'][1]['asn']=64599
        plan,configs=p.materialize(self.plan,{'R1','R2'},{'R1':'hostname R1\n','R2':'hostname R2\n'})
        self.assertEqual(plan['devices'][1]['asn'],64599)
        self.assertIn('router bgp 64599',configs['R2'])

if __name__=='__main__':unittest.main()
