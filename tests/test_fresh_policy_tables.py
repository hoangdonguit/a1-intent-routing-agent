import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import probe_fresh_policy_tables as p


class FreshTest(unittest.TestCase):
    def test_only_input_mode_differs_not_model_schema_or_bindings(self):
        a,_=p.request('vietnamese');b,_=p.request('public-spec')
        for key in ('model','options','format','think'):self.assertEqual(a[key],b[key])
        self.assertEqual(a['messages'][0],b['messages'][0])
        x=json.loads(a['messages'][1]['content']);y=json.loads(b['messages'][1]['content'])
        x.pop('intent');y.pop('specification');self.assertEqual(x,y)

    def test_failed_choices_and_oracle_not_in_payload(self):
        for mode in p.MODES:
            request,parent=p.request(mode);body=json.loads(request['messages'][1]['content'])
            self.assertNotIn('policies',body);self.assertNotIn('originate',body)
            self.assertNotIn('reference',body);self.assertNotIn('oracle',body)
            for node in body['fixed_policy_bindings']:
                self.assertNotIn('originate',node)
                for peer in node['peers']:self.assertNotIn('default',peer)
