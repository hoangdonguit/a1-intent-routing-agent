"""Fresh-choice v7: v6 inputs, new eBGP repair prompt replaced at runtime only. Offline."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v6 as prep6
import prepare_fresh_choice_dev_v7 as prep7
import run_fresh_choice_dev_v7 as run7
from a1_intent_routing import fresh_choice_controller as controller


class V7Test(unittest.TestCase):
    def test_round0_payloads_equal_v6(self):
        for e in p2.dev_entries():
            for arm in ('control', 'treatment'):
                self.assertEqual(prep7.request(e['case_id'], e['task_group'], arm), prep6.request(e['case_id'], e['task_group'], arm))

    def test_repair_prompt_extends_locked_prompt_and_is_generic(self):
        text = run7.REPAIR_PROMPT.read_text().strip()
        self.assertTrue(text.startswith(controller.ATOMIC_PROMPT))
        for banned in ('65', '10.', 'R1', 'R2', 'R3', 'dev_', 'H1'):
            self.assertNotIn(banned, text)
        self.assertIn('put_peer', text)

    def test_locked_constant_untouched_at_import(self):
        self.assertTrue(controller.ATOMIC_PROMPT.startswith('Return JSON matching the atomic action schema'))
        self.assertNotIn('put_peer', controller.ATOMIC_PROMPT)

    def test_sealed_prep_verifies_when_present(self):
        if prep7.OUT.exists():
            prep7.check(prep7.OUT)


if __name__ == '__main__':
    unittest.main()
