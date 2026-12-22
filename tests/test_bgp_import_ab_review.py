import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ops'))
from review_bgp_import_ab import verified_command,path_peer
class RawEvidenceTest(unittest.TestCase):
 def make(self,d,argv,stdout,code=0):
  p=Path(d)/'command.json';p.write_text(json.dumps({'argv':argv,'stdout':stdout,'returncode':code}));return {'file':str(p),'raw':json.loads(stdout)}
 def test_scoped_success_and_wrong_peer_rejected(self):
  query='show bgp ipv4 unicast neighbors 10.0.0.2 routes json';argv=['docker','exec','clab-a1-sixrouter-R1','vtysh','-c',query]
  with tempfile.TemporaryDirectory() as d:
   item=self.make(d,argv,'{"routes":{},"totalRoutes":0}')
   self.assertEqual(verified_command(item,'R1',query)['routes'],{})
   with self.assertRaises(ValueError):verified_command(item,'R2',query)
 def test_empty_or_changed_observation_rejected(self):
  argv=['docker','exec','clab-a1-sixrouter-R1','vtysh','-c','q']
  with tempfile.TemporaryDirectory() as d:
   item=self.make(d,argv,'{}')
   with self.assertRaises(ValueError):verified_command(item,'R1','q')
   item=self.make(d,argv,'{"routes":{},"totalRoutes":0}');item['raw']['totalRoutes']=1
   with self.assertRaises(ValueError):verified_command(item,'R1','q')
 def test_prefix_peer_marker_not_confused_with_local_origin(self):
  self.assertEqual(path_peer({'peer':{'peerId':'10.6.1.1'},'valid':True}),'10.6.1.1')
  self.assertEqual(path_peer({'peer':{'peerId':'0.0.0.0'},'local':True}),'0.0.0.0')
