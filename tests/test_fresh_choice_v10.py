"""Fresh-choice v10: eBGP-only, prompt v5 = v4 + one sentence. Offline."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v10 as prep10


class V10Test(unittest.TestCase):
    def test_prompt_v5_is_v4_plus_one_sentence(self):
        a = (ROOT / 'prompts/bgp-fresh-host-source-v4.txt').read_text()
        b = (ROOT / 'prompts/bgp-fresh-host-source-v5.txt').read_text()
        self.assertEqual(len(b.splitlines()), len(a.splitlines()) + 1)
        for line in a.splitlines():
            self.assertIn(line, b)

    def test_only_ebgp_and_globals_restored(self):
        seen = []
        saved = p2.dev_entries
        out = prep10._patched(lambda o: [e['task_group'] for e in p2.dev_entries()], None)
        self.assertEqual(set(out), {'ebgp_prefix'})
        self.assertIs(p2.dev_entries, saved)
        self.assertEqual(prep10.p9.VERSION, 'fresh-choice-atomic-prepost-v9')

    def test_request_uses_v5_prompt(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep10.MODEL, prep10.DIGEST
            r = prep10.request('dev_ebgp_prefix_01', 'ebgp_prefix', 'treatment')
        finally:
            p2.MODEL, p2.DIGEST = saved
        self.assertIn('no import binding', r['messages'][0]['content'])
        self.assertIn('router_links', r['messages'][1]['content'])


if __name__ == '__main__':
    unittest.main()
