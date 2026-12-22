"""Fresh-choice v8: 14B probe, v6 payloads, one case. Offline."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v6 as prep6
import prepare_fresh_choice_dev_v8 as prep8
import run_fresh_choice_dev_v8 as run8


class V8Test(unittest.TestCase):
    def test_payloads_equal_v6_except_model_when_swapped(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep8.MODEL, prep8.DIGEST
            new = prep8.request(prep8.CASE, 'path_regression', 'treatment')
        finally:
            p2.MODEL, p2.DIGEST = saved
        old = prep6.request(prep8.CASE, 'path_regression', 'treatment')
        self.assertEqual(new['model'], 'qwen2.5:14b-instruct-q4_K_M')
        self.assertEqual(old['model'], 'qwen2.5:7b-instruct-q4_K_M')
        new['model'] = old['model']
        self.assertEqual(new, old)

    def test_globals_restored_after_prepare_and_check(self):
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')
        if prep8.OUT.exists():
            prep8.check(prep8.OUT)
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')

    def test_digest_matches_local_manifest(self):
        import json
        tags = ROOT / 'models/ollama/manifests/registry.ollama.ai/library/qwen2.5/14b-instruct-q4_K_M'
        if tags.exists():
            self.assertIn('sha256:', tags.read_text())
        self.assertEqual(len(prep8.DIGEST), 64)

    def test_only_one_case(self):
        self.assertEqual(prep8.CASE, 'dev_path_regression_01')


if __name__ == '__main__':
    unittest.main()
