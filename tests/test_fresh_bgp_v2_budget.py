import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ops'))
import fresh_bgp_dev_v2 as v2
class BudgetTest(unittest.TestCase):
 def test_initial_budget_only(self):
  p={'options':{'num_predict':1536,'seed':539}}
  from a1_intent_routing.bgp_plan import schema
  with patch.object(v2,'_original_initial',return_value={'options':dict(p['options']),'format':schema({'R1'})}):
   out=v2.initial_request()
  self.assertEqual(out['options'],{'num_predict':4096,'seed':539})
  self.assertEqual(p['options']['num_predict'],1536)
 def test_patch_keeps_original_control_budget(self):
  initial={'options':{'num_predict':4096,'temperature':0}}
  with patch.object(v2,'_original_patch',side_effect=lambda p,*a,**k:p):
   result=v2.patch_request(initial)
  self.assertEqual(result['options'],{'num_predict':1536,'temperature':0})
  self.assertEqual(initial['options']['num_predict'],4096)

 def test_output_repair_keeps_budget_and_exposes_all_actual_defects(self):
  import json
  from types import SimpleNamespace
  from a1_intent_routing.bgp_plan import schema
  raw=json.dumps({'version':'bgp-plan-v1','policies':[{'id':'p','rules':[{'id':'r','prefix':'none','action':'deny'},{'id':'r','prefix':'192.168.2.0/24','action':'permit'}],'default':'permit'}],'devices':[{'id':'R1','asn':64599,'originate':[],'peers':[]}]})
  initial={'format':schema({'R1'}),'options':{'num_predict':4096},'messages':[{'role':'user','content':'PUBLIC ONLY'}]}
  payload,_=v2.output_repair_request(initial,raw,{'status':'fail','errors':[{'observed':'first only'}]},SimpleNamespace(measure=lambda p:{'within_budget':True}))
  text=payload['messages'][-1]['content']
  self.assertIn('Object IDs must be unique',text)
  self.assertIn('Expected canonical IPv4 prefix',text)
  self.assertEqual(payload['options']['num_predict'],4096)
  self.assertEqual(payload['messages'][-2]['content'],raw)

 def test_prefix_schema_blocks_none_without_fixing_network_values(self):
  from a1_intent_routing.bgp_plan import schema
  from jsonschema import Draft202012Validator
  with patch.object(v2,'_original_initial',return_value={'options':{},'format':schema({'R1'})}):
   payload=v2.initial_request()
  rule=payload['format']['properties']['policies']['items']['properties']['rules']['items']['properties']['prefix']
  validator=Draft202012Validator(rule)
  self.assertFalse(validator.is_valid('none'))
  self.assertFalse(validator.is_valid('999.1.2.3/24'))
  for value in ['192.168.99.0/24','0.0.0.0/0','255.255.255.255/32']:
   self.assertTrue(validator.is_valid(value))
