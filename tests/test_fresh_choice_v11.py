"""Fresh-choice v11: eBGP-only, prompt v5 = v4 + one sentence. Offline."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v11 as prep11


class V10Test(unittest.TestCase):
    def test_only_ebgp_and_globals_restored(self):
        seen = []
        saved = p2.dev_entries
        out = prep11._patched(lambda o: [e['task_group'] for e in p2.dev_entries()], None)
        self.assertEqual(set(out), {'ebgp_prefix', 'path_regression'})
        self.assertIs(p2.dev_entries, saved)
        self.assertEqual(prep11.p9.VERSION, 'fresh-choice-atomic-prepost-v9')

    def test_l0_has_no_router_links(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep11.MODEL, prep11.DIGEST
            for cid, g in (('dev_ebgp_prefix_01', 'ebgp_prefix'), ('dev_path_regression_01', 'path_regression')):
                r = prep11.request(cid, g, 'treatment')
                self.assertNotIn('"router_links":', r['messages'][1]['content'])
                self.assertNotIn('no import binding', r['messages'][0]['content'])
        finally:
            p2.MODEL, p2.DIGEST = saved

    def test_path_l0_system_prompt_is_v1_default(self):
        saved = (p2.MODEL, p2.DIGEST)
        try:
            p2.MODEL, p2.DIGEST = prep11.MODEL, prep11.DIGEST
            new = prep11.request('dev_path_regression_01', 'path_regression', 'treatment')
            base = p2.initial('dev_path_regression_01', None, prep11.BGP_TREATMENT, groups=())
        finally:
            p2.MODEL, p2.DIGEST = saved
        self.assertEqual(new['messages'][0], base['messages'][0])


if __name__ == '__main__':
    unittest.main()
