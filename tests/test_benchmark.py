"""Public payload isolation and input-mode contracts; no model, oracle or lab results."""
import json,unittest
from pathlib import Path
from unittest.mock import patch
from a1_intent_routing.benchmark import model_request
from a1_intent_routing.synet import encode,render,Unsupported
from a1_intent_routing.one_pass import load_public_case
ROOT=Path(__file__).resolve().parents[1]
class BenchmarkTests(unittest.TestCase):
 def test_all_public_payloads_are_isolated_and_modes_distinct(self):
  settings=json.loads((ROOT/'configs/one-pass-pilot.json').read_text())
  entries=json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries']
  read=Path.read_text
  def watched(p,*args,**kwargs):
   self.assertNotEqual(p.name,'oracle.json');self.assertNotIn('/reference/',str(p));self.assertNotIn('/solution/',str(p))
   return read(p,*args,**kwargs)
  with patch.object(Path,'read_text',watched):
   for e in entries:
    for mode in ('structured','vietnamese'):
     _,_,r=model_request(ROOT,e['case_id'],e['split'],mode,settings)
     public=json.loads(r['messages'][1]['content'])
     self.assertEqual('intent' in public,mode=='vietnamese')
     self.assertEqual('specification' in public,mode=='structured')
     self.assertNotIn('oracle',public);self.assertNotIn('routing_checks',public)
     if mode=='structured':
      spec=public['specification'];self.assertNotIn('next_hop',json.dumps(spec));self.assertNotIn('interface_costs',json.dumps(spec));self.assertNotIn('prefix_checks',spec)
 def test_synet_adapter_never_solves_missing_tuple_and_refuses_other_modes(self):
  case,t,base=load_public_case(ROOT,'dev_static_01');public=json.loads((ROOT/'data/structured/dev_static_01.json').read_text())
  facts,req,mapping=encode(t,public,base)
  self.assertIn('+Fwd("H2", "R1", "R2", "static").',req)
  self.assertIn('-Fwd("H2", "R1", "R3", "static").',req)
  self.assertEqual(render({'static_routes':{},'ospf_costs':[]},mapping,base),base)
  public['allowed_protocols']=['ospf']
  with self.assertRaises(Unsupported):encode(t,public,base)
