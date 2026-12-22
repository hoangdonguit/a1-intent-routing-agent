"""Audit actual pilot HTTP/evaluator artifacts; no synthetic model output here."""
import json
import os
from pathlib import Path
import unittest

from a1_intent_routing.one_pass import load_public_case,build_request

ROOT=Path(__file__).resolve().parents[2]


class OnePassEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('A1_PILOT_RUN')
        if not value:raise unittest.SkipTest('Set A1_PILOT_RUN to an actual completed one-pass run')
        cls.directory=Path(value).resolve()
        cls.summary=json.loads((cls.directory/'summary.json').read_text())
        cls.settings=json.loads((cls.directory/'settings.json').read_text())
        cls.records=[(Path(p),json.loads(Path(p).read_text())) for p in cls.summary['records']]

    def test_independent_single_calls_and_only_development(self):
        self.assertEqual(len(self.records),4)
        self.assertEqual([r['phase'] for _,r in self.records].count('smoke'),1)
        self.assertEqual({r['case_id'] for _,r in self.records if r['phase']=='pilot'},
                         {'dev_static_01','dev_ospf_01','dev_path_regression_01'})
        for path,record in self.records:
            self.assertEqual(record['repair_count'],0)
            self.assertEqual(record['generation_calls'],1)
            self.assertTrue(record['pilot_only'])
            self.assertFalse(record['official_evaluation'])
            self.assertTrue((path.parent/'raw-response.json').is_file())

    def test_actual_requests_contain_only_allowed_inputs(self):
        for path,record in self.records:
            case,topology,base=load_public_case(ROOT,record['case_id'])
            request=json.loads((path.parent/'request.json').read_text())
            self.assertEqual(request,build_request(case,topology,base,self.settings))
            public=json.loads(request['messages'][1]['content'])
            self.assertEqual(set(public),{'case_id','task_group','intent','constraints','routing_requirements','topology','base_configs'})
            self.assertNotIn('tools',request)
            self.assertFalse(request['stream'])

    def test_metrics_are_from_saved_http_response_and_failures_retained(self):
        for path,record in self.records:
            raw=json.loads((path.parent/'raw-response.json').read_text())
            for name,field in [('input_tokens','prompt_eval_count'),('output_tokens','eval_count')]:
                self.assertEqual(record[name],raw.get(field))
            self.assertGreaterEqual(record['client_latency_seconds'],0)
            self.assertGreaterEqual(record['total_seconds'],record['client_latency_seconds'])
            self.assertEqual(record['llm_seconds'],raw['total_duration']/1e9)
            if record.get('evaluation'):
                evaluation=json.loads(Path(record['evaluation']).read_text())
                self.assertEqual(record['status'],evaluation['status'])
                self.assertEqual(record['syntax_status'],evaluation['syntax']['status'])
