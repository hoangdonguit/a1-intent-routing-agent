from copy import deepcopy
import unittest
from a1_intent_routing.single_policy_update import apply,VERSION


class SinglePolicyTest(unittest.TestCase):
    def test_explicit_bad_choice_preserved_and_other_objects_unchanged(self):
        source={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':['192.168.1.0/24'],'peers':[]}],
                'policies':[{'id':'P1','default':'permit','rules':[]},{'id':'P2','default':'permit','rules':[]}]}
        before=deepcopy(source)
        result=apply(source,{'version':VERSION,'policy':{'id':'P1','default':'deny','rules':[]}})
        self.assertEqual(result['devices'],source['devices']);self.assertEqual(result['policies'][1],source['policies'][1])
        self.assertEqual(result['policies'][0]['default'],'deny');self.assertEqual(source,before)

    def test_unknown_policy_not_inferred(self):
        source={'version':'bgp-plan-v1','devices':[],'policies':[{'id':'P1','default':'permit','rules':[]}]}
        with self.assertRaises(ValueError):apply(source,{'version':VERSION,'policy':{'id':'unknown','default':'permit','rules':[]}})
