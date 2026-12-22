"""Fresh-choice v3: task-aware prompts. Offline; no model, no lab."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
import prepare_fresh_choice_dev_v3 as prep3
import prepare_fresh_choice_dev_v2 as p2

STATIC = (ROOT / 'prompts/frr-system-v6-static-only.txt').read_text()
BGP3 = (ROOT / 'prompts/bgp-fresh-host-source-v3.txt').read_text()
BGP2 = (ROOT / 'prompts/bgp-fresh-host-source-v2.txt').read_text()
# Case-specific content that must never appear in a generic prompt.
SPECIFIC = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b|\bAS?\s?\d{4,}\b|\b[Rr]\d\b|\bH\d\b|dev_|eval_|65\d{3}')


class PromptTest(unittest.TestCase):
    def test_prompts_are_generic(self):
        for name, text in (('static', STATIC), ('bgp3', BGP3)):
            self.assertIsNone(SPECIFIC.search(text), name)

    def test_static_prompt_has_no_dynamic_protocol_grammar(self):
        for forbidden in ('router ospf\n', 'ospf router-id', 'router bgp <', 'passive-interface', 'route-map <'):
            self.assertNotIn(forbidden, STATIC)
        self.assertIn('allowed_protocols', STATIC)
        self.assertIn('ip route <destination-network>', STATIC)

    def test_bgp3_is_v2_plus_one_peer_address_rule(self):
        old, new = BGP2.splitlines(), BGP3.splitlines()
        self.assertEqual([l for l in new if l in old], old)
        added = ' '.join(l for l in new if l not in old)
        self.assertIn('never an address of the router being configured', added)
        self.assertEqual(len([l for l in new if l not in old]), 4)


class PrepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = p2.dev_entries()

    def test_only_changed_groups_differ_and_only_in_system_prompt(self):
        for e in self.entries:
            a, b = (prep3.request(e['case_id'], e['task_group'], arm) for arm in ('control', 'treatment'))
            self.assertTrue(p2.only_system_prompt_differs(a, b), e['case_id'])
            self.assertEqual(a != b, e['task_group'] in prep3.CHANGED_GROUPS, e['case_id'])

    def test_ospf_payload_equals_closed_v5_arm(self):
        for e in self.entries:
            if e['task_group'] == 'ospf':
                self.assertEqual(prep3.request(e['case_id'], 'ospf', 'treatment'),
                                 p2.initial(e['case_id'], 'frr-system-v5-interface-order', groups=('ospf',)))

    def test_treatment_system_prompts_are_the_new_files(self):
        for e in self.entries:
            system = prep3.request(e['case_id'], e['task_group'], 'treatment')['messages'][0]['content']
            if e['task_group'] in ('static', 'path_regression'):
                self.assertEqual(system, STATIC)
            elif e['task_group'] == 'ebgp_prefix':
                self.assertEqual(system, BGP3)

    def test_control_arm_reproduces_closed_run_04_payloads(self):
        run = ROOT / 'runs/fresh-choice-dev-v2-treatment-20261208-04/trials'
        if not run.exists():
            self.skipTest('closed run not present')
        for e in self.entries:
            if e['task_group'] in ('path_regression', 'ebgp_prefix'):
                saved = json.loads((run / (e['case_id'] + '--B1--0') / 'round-0/payload.json').read_text())
                self.assertEqual(prep3.request(e['case_id'], e['task_group'], 'control')['messages'], saved['messages'])

    def test_sealed_prep_and_run_verify_when_present(self):
        if not prep3.OUT.exists():
            self.skipTest('prep not generated')
        prep3.check(prep3.OUT)


if __name__ == '__main__':
    unittest.main()
