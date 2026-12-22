"""Fresh-choice v6 wiring: router_links input for path and eBGP. Offline; no model, no lab."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops'), str(ROOT / 'src')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v6 as prep6
import run_fresh_choice_dev_v6 as run6
import run_fresh_choice_dev_v4 as run4
import run_fresh_choice_dev_v5 as run5


def user(payload):
    return json.loads(payload['messages'][1]['content'])


class PrepTest(unittest.TestCase):
    def test_arms_identical_and_links_only_in_path_and_ebgp(self):
        for e in p2.dev_entries():
            a, b = (prep6.request(e['case_id'], e['task_group'], arm) for arm in ('control', 'treatment'))
            self.assertEqual(a, b)
            has = 'router_links' in user(a)
            self.assertEqual(has, e['task_group'] in ('path_regression', 'ebgp_prefix'), e['case_id'])

    def test_static_and_ospf_payloads_equal_v5(self):
        for e in p2.dev_entries():
            if e['task_group'] in ('static', 'ospf'):
                old = prep6.p2.initial(e['case_id'], prep6.FRR['treatment'].get(e['task_group']),
                                       'bgp-fresh-host-source-v3', groups=(e['task_group'],) if prep6.FRR['treatment'].get(e['task_group']) else ())
                self.assertEqual(prep6.request(e['case_id'], e['task_group'], 'treatment'), old)

    def test_prompts_are_one_sentence_additions(self):
        for new, old in (('frr-system-v7-adjacency', 'frr-system-v6-static-only'),
                         ('bgp-fresh-host-source-v4', 'bgp-fresh-host-source-v3')):
            n = (ROOT / 'prompts' / (new + '.txt')).read_text().splitlines()
            o = (ROOT / 'prompts' / (old + '.txt')).read_text().splitlines()
            self.assertEqual([l for l in n if l not in o and l.strip()][0].split()[0:3], ['The', 'user', 'JSON'])
            self.assertEqual([l for l in o if l not in n], [])

    def test_no_oracle_or_reference_in_router_links(self):
        text = json.dumps(user(prep6.request('dev_path_regression_01', 'path_regression', 'treatment'))['router_links'])
        for banned in ('solution', 'oracle', 'reference', 'required_path'):
            self.assertNotIn(banned, text)

    def test_ebgp_links_carry_neighbor_asn(self):
        rows = user(prep6.request('dev_ebgp_prefix_01', 'ebgp_prefix', 'treatment'))['router_links']
        self.assertTrue(all('neighbor_asn' in r for items in rows.values() for r in items))

    def test_sealed_prep_verifies_when_present(self):
        if prep6.OUT.exists():
            prep6.check(prep6.OUT)


class WiringTest(unittest.TestCase):
    def test_runner_uses_v4_feedback_not_v5(self):
        self.assertTrue(run6.run4.next_payload is run4.next_payload)
        self.assertIsNot(run4.next_payload, run5.next_payload)


if __name__ == '__main__':
    unittest.main()
