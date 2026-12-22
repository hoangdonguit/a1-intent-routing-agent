"""Public eBGP scope survives both payload renderers; no model/lab calls."""
import json
from pathlib import Path
import unittest
from a1_intent_routing.benchmark import model_request,select_prompt
ROOT=Path(__file__).resolve().parents[1]

class BgpPeeringParityTests(unittest.TestCase):
    def test_all_eight_bgp_cases_explicit_both_endpoint_inter_as_scope(self):
        entries=json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries']
        settings=json.loads((ROOT/'configs/experiment-v2.json').read_text())
        prompt,_,_=select_prompt(ROOT);count=0
        for e in entries:
            if e['task_group']!='ebgp_prefix':continue
            count+=1
            public,topology,structured=model_request(ROOT,e['case_id'],e['split'],'structured',settings,system_prompt=prompt)
            _,_,vietnamese=model_request(ROOT,e['case_id'],e['split'],'vietnamese',settings,system_prompt=prompt)
            a=json.loads(structured['messages'][1]['content']);b=json.loads(vietnamese['messages'][1]['content'])
            bgp=a['specification']['bgp']
            self.assertEqual(bgp['peering_scope'],'all_inter_as_router_links')
            self.assertEqual(bgp['peering_endpoints'],'both_ends')
            self.assertIn('ở cả hai đầu của mọi link router–router có ASN khác nhau',b['intent'])
            self.assertEqual(a['topology'],b['topology']);self.assertEqual(a['base_configs'],b['base_configs'])
            self.assertEqual(bgp['asns'],b['fixed_asns'])
            self.assertEqual(structured['messages'][0],vietnamese['messages'][0])
            self.assertEqual(structured['options'],vietnamese['options'])
            self.assertNotIn('peer_addresses',bgp);self.assertNotIn('neighbors',bgp)
        self.assertEqual(count,8)
