from copy import deepcopy
import json
import unittest
from a1_intent_routing.compact_feedback import payload, observations


class CompactFeedbackTest(unittest.TestCase):
    def setUp(self):
        self.plan={'version':'bgp-plan-v1','policies':[], 'devices':[{
            'id':'R1','asn':65001,'originate':[],'peers':[]}]}
        self.initial={'messages':[{'role':'user','content':'public only'}],
                      'options':{'num_ctx':12288,'num_predict':3072}}
        self.result={'status':'fail','reports':[{'tool':'lab_ping_tester','errors':[
            {'status':'fail','device':'R1','property':str(i),'observed':['x'*1000]*10}
            for i in range(20)]}]}

    def test_a1_only_literal_fail_preserves_request_and_plan(self):
        before=deepcopy(self.initial);parent=deepcopy(self.plan)
        p=payload(self.initial,'A1',self.plan,self.result,None)
        self.assertEqual(p['messages'][-1]['content'],'FAIL')
        self.assertEqual(json.loads(p['messages'][-2]['content']),self.plan)
        self.assertEqual(p['options'],self.initial['options'])
        self.assertEqual(self.initial,before);self.assertEqual(self.plan,parent)

    def test_findings_bounded_not_called_exhaustive(self):
        v=observations(self.result,self.plan,None)
        self.assertEqual(len(v['root_findings']),3)
        self.assertEqual(len(v['root_findings'][0]['observed']),3)
        self.assertIn('truncated',v['root_findings'][0]['observed'][0])
        self.assertIn('not an exhaustive',v['finding_selection'])

    def test_b1_never_repaired(self):
        with self.assertRaises(ValueError):payload(self.initial,'B1',self.plan,self.result,None)
