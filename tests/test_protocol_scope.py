import tempfile,unittest
from pathlib import Path
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.one_pass import parse_configs,ModelOutputError
class ScopeTests(unittest.TestCase):
 def test_wrong_fixed_asn_is_a_violation_even_if_bgp_syntax_valid(self):
  from types import SimpleNamespace
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'R1.conf';p.write_text('router bgp 65099\n')
   topology=SimpleNamespace(nodes=[])
   result=check_protocols(topology,{'R1':p},['bgp'],fixed_asns={'R1':65001})
   self.assertEqual(result['status'],'fail')
   p.write_text('router bgp 65001\n');self.assertEqual(check_protocols(topology,{'R1':p},['bgp'],fixed_asns={'R1':65001})['status'],'pass')
 def test_out_of_scope_protocol_is_not_executed_as_missing_daemon(self):
  import json
  response={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'router rip\n'}})}}
  with self.assertRaises(ModelOutputError):parse_configs(response,['R1'])

 def test_peer_remote_asn_matches_public_remote_endpoint(self):
  from types import SimpleNamespace as N
  a=N(name='A',kind='router',interfaces=[N(name='eth1',ipv4='192.0.2.1/30')])
  b=N(name='B',kind='router',interfaces=[N(name='eth9',ipv4='192.0.2.2/30')])
  t=N(nodes=[a,b],links=[N(a=N(node='A',interface='eth1'),b=N(node='B',interface='eth9'))])
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'A.conf';p.write_text('router bgp 64501\n neighbor 192.0.2.2 remote-as 64599\n')
   result=check_protocols(t,{'A':p},['bgp'],fixed_asns={'A':64501,'B':64502})
   error=next(e for e in result['errors'] if e['property']=='bgp_peer_asn')
   self.assertEqual(error['expected']['remote_as'],64502)
   self.assertEqual(error['observed']['remote_as'],64599)
   p.write_text('router bgp 64501\n neighbor 192.0.2.2 remote-as 64502\n')
   self.assertEqual(check_protocols(t,{'A':p},['bgp'],fixed_asns={'A':64501,'B':64502})['status'],'pass')
   p.write_text('router bgp 64501\n neighbor 192.0.2.2 remote-as external\n')
   self.assertFalse(any(e['property']=='bgp_peer_asn' for e in check_protocols(t,{'A':p},['bgp'],fixed_asns={'A':64501,'B':64502})['checks']))
