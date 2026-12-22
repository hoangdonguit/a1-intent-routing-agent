import unittest
from a1_intent_routing.bgp_obligation_reporting import unchanged_open_actions
class ReportingTest(unittest.TestCase):
 def data(self):
  p={'policies':[{'id':'p','rules':[],'default':'permit'}],'devices':[{'id':'R1','originate':[],'peers':[{'id':'R6','address':'10.6.6.1','import':'p','export':'p'}]}]}
  patch={'actions':[{'op':'set_peer_policy','device_id':'R1','peer_id':'R6','direction':'export','policy':{'rules':[],'default':'permit'}}]}
  return p,patch
 def test_unchanged_export_reported_only_if_still_open(self):
  p,patch=self.data();row={'id':'OUT:R1:10.6.6.1:out:H2','family':'OUT','router_applying':'R1','peer_ip':'10.6.6.1','direction':'out','state':'open'}
  self.assertEqual(len(unchanged_open_actions(p,p,patch,{'rows':[row]})),1)
  self.assertEqual(unchanged_open_actions(p,p,patch,{'rows':[dict(row,state='resolved')]}),[])
 def test_unrelated_open_IN_not_blamed_on_unchanged_OUT(self):
  p,patch=self.data();row={'id':'IN:R1:10.6.6.1:in','family':'IN','router_applying':'R1','peer_ip':'10.6.6.1','direction':'in','state':'open'}
  self.assertEqual(unchanged_open_actions(p,p,patch,{'rows':[row]}),[])
