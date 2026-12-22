from copy import deepcopy
import unittest
from a1_intent_routing.bgp_policy_table_update import apply,passthrough


class PolicyTableTest(unittest.TestCase):
    def setUp(self):
        self.parent={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':['192.168.1.0/24'],'peers':[]}],
                     'policies':[{'id':'P1','default':'permit','rules':[]}]}

    def test_roundtrip_and_source_immutable(self):
        before=deepcopy(self.parent);self.assertEqual(apply(self.parent,passthrough(self.parent)),before)
        self.assertEqual(self.parent,before)

    def test_wrong_network_decisions_are_not_rescued(self):
        wire=passthrough(self.parent);wire['originate'][0]['prefixes']=[];wire['policies'][0]['default']='deny'
        result=apply(self.parent,wire)
        self.assertEqual(result['devices'][0]['originate'],[]);self.assertEqual(result['policies'][0]['default'],'deny')
        self.assertEqual(result['devices'][0]['asn'],65001)

    def test_missing_duplicate_or_unknown_objects_rejected(self):
        for mutate in [lambda w:w.update(originate=[]),lambda w:w.update(policies=[]),
                       lambda w:w['policies'][0].update(id='unknown'),lambda w:w.update(asn=123)]:
            wire=passthrough(self.parent);mutate(wire)
            with self.assertRaises(ValueError):apply(self.parent,wire)
