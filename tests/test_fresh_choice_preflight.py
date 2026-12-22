"""Public request/fairness checks, without a tokenizer or model call."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fresh_choice_preflight', ROOT / 'ops/prepare_fresh_choice_dev.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class PreflightTest(unittest.TestCase):
    def test_all_eight_requests_are_public_only_and_pinned(self):
        entries = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
        for entry in (e for e in entries if e['split'] == 'dev'):
            reads = []
            original = Path.read_text
            def record(path, *args, **kwargs):
                reads.append(str(path))
                return original(path, *args, **kwargs)
            with patch.object(Path, 'read_text', record):
                payload = runner.initial(entry['case_id'])
            self.assertFalse(any('/reference/' in p or 'oracle' in p or '/runs/' in p
                                 or '/fixtures/' in p for p in reads), reads)
            self.assertEqual(payload['model'], runner.MODEL)
            self.assertEqual(payload['options'], runner.OPTIONS)
            self.assertEqual(len(payload['messages']), 2)
            self.assertEqual(payload, runner.initial(entry['case_id']))

    def test_bgp_schema_has_no_prefilled_source_or_peer(self):
        request = runner.initial('dev_ebgp_prefix_02')
        body = json.loads(request['messages'][1]['content'])
        self.assertNotIn('parent', body)
        self.assertNotIn('policies', body)
        device = request['format']['properties']['devices']['items']['properties']
        self.assertIn('asn', device)
        self.assertIn('peers', device)
        self.assertNotIn('originate', device)
        self.assertNotIn('default', request['format']['properties']['source_router_for_host_lan'])
