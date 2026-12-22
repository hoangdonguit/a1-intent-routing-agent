from copy import deepcopy
import unittest
from a1_intent_routing import bgp_object_transaction as p
from a1_intent_routing.bgp_plan import PlanError
class TransactionTest(unittest.TestCase):
    def setUp(self):
        self.parent={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':['192.168.1.0/24'],
          'peers':[{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import':'P','export':'P'}]}],
          'policies':[{'id':'P','rules':[],'default':'deny'}]}
    def wire(self,actions):return {'version':p.VERSION,'actions':actions}
    def test_duplicate_origin_write_rejected_without_union(self):
        before=deepcopy(self.parent)
        actions=[{'op':'set_originate','device_id':'R1','prefixes':[x]} for x in ('192.168.1.0/24','192.168.3.0/24')]
        with self.assertRaises(PlanError) as error:p.apply(self.parent,self.wire(actions))
        self.assertEqual(error.exception.path,'$.actions.1');self.assertEqual(self.parent,before)
    def test_one_replacement_is_literal_not_append(self):
        candidate=p.apply(self.parent,self.wire([{'op':'set_originate','device_id':'R1','prefixes':['192.168.9.0/24']}]))
        self.assertEqual(candidate['devices'][0]['originate'],['192.168.9.0/24'])
    def test_distinct_import_export_allowed(self):
        actions=[{'op':'set_peer_policy','device_id':'R1','peer_id':'peer','direction':d,'policy':{'rules':[],'default':'permit'}} for d in ('import','export')]
        self.assertEqual(p.apply(self.parent,self.wire(actions))['devices'][0]['asn'],65001)
    def test_whole_peer_then_subfield_rejected(self):
        actions=[{'op':'put_peer','device_id':'R1','peer':{'id':'peer','address':'10.0.0.2','remote_as':65002,'ipv4':True,'import_policy':{'rules':[],'default':'permit'},'export_policy':{'rules':[],'default':'permit'}}},
          {'op':'set_peer_policy','device_id':'R1','peer_id':'peer','direction':'export','policy':{'rules':[],'default':'deny'}}]
        with self.assertRaises(PlanError):p.apply(self.parent,self.wire(actions))
    def test_wrong_asn_not_corrected(self):
        candidate=p.apply(self.parent,self.wire([{'op':'set_asn','device_id':'R1','asn':64599}]))
        self.assertEqual(candidate['devices'][0]['asn'],64599)
    def test_unknown_peer_not_invented(self):
        with self.assertRaises(PlanError):p.apply(self.parent,self.wire([{'op':'set_peer_policy','device_id':'R1','peer_id':'unknown','direction':'export','policy':{'rules':[],'default':'permit'}}]))
if __name__=='__main__':unittest.main()
