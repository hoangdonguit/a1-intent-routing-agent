"""Fresh-choice v9: 14B, all dev cases, repair prompt at runtime. Offline."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v6 as prep6
import prepare_fresh_choice_dev_v9 as prep9
import run_fresh_choice_dev_v9 as run9
from a1_intent_routing import fresh_choice_controller as controller


class V9Test(unittest.TestCase):
    def test_payloads_equal_v6_except_model(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep9.MODEL, prep9.DIGEST
            new = {e['case_id']: prep9.request(e['case_id'], e['task_group'], 'treatment') for e in p2.dev_entries()}
        finally:
            p2.MODEL, p2.DIGEST = saved
        for e in p2.dev_entries():
            old = prep6.request(e['case_id'], e['task_group'], 'treatment')
            self.assertEqual(new[e['case_id']]['model'], 'qwen2.5:14b-instruct-q4_K_M')
            n = dict(new[e['case_id']], model=old['model'])
            self.assertEqual(n, old)

    def test_locked_prompt_untouched_at_import_and_globals_restored(self):
        self.assertNotIn('put_peer', controller.ATOMIC_PROMPT)
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')
        if prep9.OUT.exists():
            prep9.check(prep9.OUT)
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')

    def test_repair_prompt_is_the_v7_one(self):
        self.assertTrue(run9.REPAIR_PROMPT.read_text().startswith(controller.ATOMIC_PROMPT))


if __name__ == '__main__':
    unittest.main()
