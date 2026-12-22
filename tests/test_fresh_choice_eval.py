"""Evaluation-split runner wiring (offline): split mapping, no oracle in payloads, L0/L1 difference, eBGP excluded."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import eval_common as ec
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_eval_l0 as l0
import prepare_fresh_choice_eval_l1 as l1


def build(mod, cid, group):
    saved = (p2.MODEL, p2.DIGEST)
    try:
        p2.MODEL, p2.DIGEST = mod.MODEL, mod.DIGEST
        return mod.request(cid, group, 'treatment')
    finally:
        p2.MODEL, p2.DIGEST = saved


class EvalWiringTest(unittest.TestCase):
    def test_entries_are_evaluation_and_no_ebgp(self):
        rows = ec.eval_entries()
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(r['split'] == 'evaluation' and r['case_id'].startswith('evaluation_') for r in rows))
        self.assertNotIn('ebgp_prefix', {r['task_group'] for r in rows})

    def test_payload_has_no_oracle_and_14b(self):
        for cid, group in (('evaluation_static_01', 'static'), ('evaluation_ospf_01', 'ospf'), ('evaluation_path_regression_01', 'path_regression')):
            r = build(l1, cid, group)
            text = json.dumps(r)
            self.assertEqual(r['model'], 'qwen2.5:14b-instruct-q4_K_M')
            for forbidden in ('oracle', 'routing_checks', 'regression_checks', 'reference'):
                self.assertNotIn(forbidden, text, cid)

    def test_l1_path_has_router_links_l0_does_not(self):
        cid = 'evaluation_path_regression_01'
        self.assertIn('"router_links":{', build(l1, cid, 'path_regression')['messages'][1]['content'])
        self.assertNotIn('"router_links":{', build(l0, cid, 'path_regression')['messages'][1]['content'])
        self.assertEqual(build(l1, 'evaluation_static_01', 'static'), build(l0, 'evaluation_static_01', 'static'))

    def test_globals_restored(self):
        build(l1, 'evaluation_static_01', 'static')
        self.assertEqual(p2.MODEL, 'qwen2.5:7b-instruct-q4_K_M')
        self.assertEqual(p2.dev_entries.__name__, 'dev_entries')


if __name__ == '__main__':
    unittest.main()
