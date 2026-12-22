"""Contracts for the bounded model comparison; no generation or Docker."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
spec = importlib.util.spec_from_file_location('pair_objects', ROOT / 'ops/compare_bgp_7b_objects.py')
pair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pair)


class PairContractsTest(unittest.TestCase):
    def test_only_model_changes_and_parent_payload_is_immutable(self):
        source = {'model': '4B', 'messages': [{'role': 'user', 'content': 'FAIL'}],
                  'options': {'num_ctx': 12288, 'seed': 539}, 'format': {'type': 'object'}}
        original = deepcopy(source)
        result = pair.paired_payload(source)
        self.assertEqual(source, original)
        self.assertEqual(result['model'], pair.TAG)
        result['model'] = source['model']
        self.assertEqual(result, source)

    def test_manifest_tamper_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'plan.json').write_text(json.dumps({'files': {}}))
            (out / 'plan.sha256').write_text(pair.sha(out / 'plan.json'))
            with patch.object(pair, 'OUT', out):
                pair.checked()
                (out / 'plan.json').write_text('{}')
                with self.assertRaisesRegex(RuntimeError, 'Plan drift'):
                    pair.checked()


if __name__ == '__main__':
    unittest.main()
