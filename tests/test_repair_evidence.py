import json,unittest
from copy import deepcopy
from types import SimpleNamespace
from a1_intent_routing.repair_evidence import request

class EvidenceContextTest(unittest.TestCase):
    def setUp(self):
        self.initial={'messages':[{'role':'user','content':'public'}],'options':{'seed':539},'format':{'type':'object'}}
        self.guard=SimpleNamespace(measure=lambda payload:{'within_budget':True})
        self.result={'status':'fail','errors':[{'tool':'output_validator','property':'output_contract','observed':'invalid prefix'}]}
    def test_invalid_latest_raw_not_replaced_with_old_plan(self):
        seen=[]
        def groups(result,plan):seen.append(plan);return result['errors']
        p,_=request(self.initial,'A2','{invalid latest',self.result,self.guard,groups,{'old':'valid'})
        self.assertEqual(p['messages'][-2]['content'],'{invalid latest');self.assertEqual(seen,[None])
    def test_a1_receives_literal_fail_only(self):
        p,_=request(self.initial,'A1','own',self.result,self.guard,lambda *args: (_ for _ in ()).throw(AssertionError()))
        self.assertEqual(p['messages'][-1],{'role':'user','content':'FAIL'});self.assertNotIn('invalid prefix',json.dumps(p))
    def test_same_schema_options_and_no_mutation(self):
        before=deepcopy(self.initial)
        a,_=request(self.initial,'A1','own',self.result,self.guard,lambda *args:[])
        b,_=request(self.initial,'A2','own',self.result,self.guard,lambda r,p:r['errors'])
        self.assertEqual(a['format'],b['format']);self.assertEqual(a['options'],b['options']);self.assertEqual(self.initial,before)
    def test_origination_precedes_cascades(self):
        errors=[{'tool':'guard','property':'all_local_imports_blocked:x'}]*8+[{'tool':'guard','property':'required_network:x'}]
        p,_=request(self.initial,'A2','own',{'status':'fail','errors':errors},self.guard,lambda r,p:r['errors'])
        self.assertEqual(json.loads(p['messages'][-1]['content'])['findings'][0]['property'],'required_network:x')
    def test_overflow_blocks_without_hiding_raw(self):
        guard=SimpleNamespace(measure=lambda payload:{'within_budget':False})
        with self.assertRaises(ValueError):request(self.initial,'A2','large raw',self.result,guard,lambda r,p:r['errors'])
    def test_b1_cannot_receive_feedback(self):
        with self.assertRaises(ValueError):request(self.initial,'B1','own',self.result,self.guard,lambda *args:[])

if __name__=='__main__':unittest.main()
