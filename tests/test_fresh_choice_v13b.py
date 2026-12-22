"""v13b: ladder rung 4B; payloads equal v10-style L2 payloads except the model. Offline."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v13b as prep


class RungTest(unittest.TestCase):
    def test_model_and_prompt(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep.MODEL, prep.DIGEST
            r = prep.request('dev_ebgp_prefix_01', 'ebgp_prefix', 'treatment')
        finally:
            p2.MODEL, p2.DIGEST = saved
        self.assertEqual(r['model'], 'qwen3:4b-instruct-2507-q4_K_M')
        self.assertIn('no import binding', r['messages'][0]['content'])
        self.assertEqual(len(prep.DIGEST), 64)

    def test_globals_restored(self):
        prep._patched(lambda o: None, None)
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')


if __name__ == '__main__':
    unittest.main()
