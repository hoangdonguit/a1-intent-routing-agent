import socket,struct,unittest
from types import SimpleNamespace as NS
from a1_intent_routing.packet_capture import decode_echo,analyze_paths
SRC='192.168.1.10';DST='192.168.2.10'
def frame(kind=8,ttl=64):
 ethernet=b'\0'*12+struct.pack('!H',0x0800)
 ip=struct.pack('!BBHHHBBH4s4s',0x45,0,28,0,0,ttl,1,0,socket.inet_aton(SRC),socket.inet_aton(DST))
 return ethernet+ip+struct.pack('!BBHHH',kind,0,0,7,1)
def topology():
 edges=[('H1','R1'),('R1','R2'),('R1','R3'),('R3','R2'),('R2','H2')]
 return NS(links=[NS(a=NS(node=a),b=NS(node=b)) for a,b in edges])
def packet(ttl):return {'identifier':7,'sequence':1,'ttl':ttl}
class PacketCaptureTests(unittest.TestCase):
 def test_only_exact_forward_echo_requests_are_counted(self):
  self.assertEqual(decode_echo(frame(),SRC,DST),packet(64))
  self.assertIsNone(decode_echo(frame(kind=0),SRC,DST))
  self.assertIsNone(decode_echo(frame(),DST,SRC))
  self.assertIsNone(decode_echo(b'bad',SRC,DST))
 def test_directed_path_does_not_require_any_echo_reply(self):
  captures={n:{'packets':[packet(ttl)]} for n,ttl in [('R1',64),('R2',63),('H2',62)]}
  result=analyze_paths(captures,'H1','H2',topology())
  self.assertTrue(result['delivered']);self.assertEqual(result['paths'],[['H1','R1','R2','H2']]);self.assertIsNone(result['evidence_gap'])
 def test_missing_hop_cannot_be_inferred_from_a_shortcut_edge(self):
  captures={n:{'packets':[packet(ttl)]} for n,ttl in [('R1',64),('R2',62),('H2',61)]}
  result=analyze_paths(captures,'H1','H2',topology())
  self.assertTrue(result['delivered']);self.assertFalse(result['paths']);self.assertTrue(result['evidence_gap'])
 def test_wrong_but_complete_path_is_retained_as_observation(self):
  captures={n:{'packets':[packet(ttl)]} for n,ttl in [('R1',64),('R3',63),('R2',62),('H2',61)]}
  result=analyze_paths(captures,'H1','H2',topology())
  self.assertEqual(result['paths'],[['H1','R1','R3','R2','H2']])
 def test_absence_of_receiver_capture_is_not_delivery(self):
  captures={'R1':{'packets':[packet(64)]},'H2':{'packets':[]}}
  result=analyze_paths(captures,'H1','H2',topology())
  self.assertFalse(result['delivered']);self.assertFalse(result['paths'])
