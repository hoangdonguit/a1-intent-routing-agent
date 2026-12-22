import sys,json,unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
from diagnose_observed_bgp_objects import build_payload
from a1_intent_routing import bgp_inline_compiler_v3 as codec

class ObservedRepairTest(unittest.TestCase):
    def setUp(self):
        self.plan={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':[],
          'peers':[{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'P','export':'P'}]}],
          'policies':[{'id':'P','rules':[],'default':'deny'}]}
    def test_payload_retains_mixed_coverage_and_actual_export_failure(self):
        result={'reports':[{'tool':'batfish_verifier','errors':[{'property':'bgp_origination_coverage','observed':[{'device':'R1','prefix':'192.168.2.0/24','statement':'network 192.168.2.0/24'}]}]},
          {'tool':'bgp_export_tester','errors':[{'device':'R1','property':'advertised:10.0.0.2:192.168.2.0/24','expected':False,'observed':{'advertised':True}}]}]}
        initial={'messages':[{'role':'system','content':'old'},{'role':'user','content':'PUBLIC'}],'options':{'num_predict':4096}}
        before=deepcopy(initial);p=build_payload(initial,self.plan,result)
        self.assertEqual(initial,before);self.assertEqual(p['options']['num_predict'],1536)
        rows=json.loads(p['messages'][-1]['content'])['observed_failures_and_coverage'];self.assertEqual(len(rows),2)
        self.assertEqual(p['messages'][1]['content'],'PUBLIC');self.assertEqual(rows[1]['observed'],{'advertised':True})
    def test_wrong_object_decision_is_preserved(self):
        wire={'version':'bgp-inline-policy-actions-v1','actions':[{'op':'set_asn','device_id':'R1','asn':64599}]}
        candidate=codec.apply(self.plan,wire);self.assertEqual(candidate['devices'][0]['asn'],64599)
        self.assertEqual(self.plan['devices'][0]['asn'],65001)
    def test_unknown_peer_rejected_not_filled(self):
        wire={'version':'bgp-inline-policy-actions-v1','actions':[{'op':'set_peer_policy','device_id':'R1','peer_id':'unknown','direction':'export','policy':{'rules':[],'default':'permit'}}]}
        with self.assertRaises(ValueError):codec.apply(self.plan,wire)

if __name__=='__main__':unittest.main()
