"""Fresh-choice v2: guard, A2 detail, prompt ablation prep. Offline; no model, no lab."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
import run_fresh_choice_dev_v2 as runner
import prepare_fresh_choice_dev_v2 as prep
from a1_intent_routing import bgp_fresh_choice as choice
from a1_intent_routing import fresh_choice_controller as flow
from a1_intent_routing import fresh_choice_v2 as v2

spec = importlib.util.spec_from_file_location('replay_v2', ROOT / 'ops/replay_fresh_choice_v2_offline.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)

V1_RUN = ROOT / 'runs/fresh-choice-dev-20261207-01'


def peer(export):
    return {'id': 'p1', 'address': '10.0.0.2', 'remote_as': 65002, 'ipv4': True,
            'import': 'none', 'export': export}


def wire(export='GHOST', declared=()):
    return {'version': choice.VERSION, 'source_router_for_host_lan': {},
            'policies': [{'id': name, 'rules': [], 'default': 'permit'} for name in declared],
            'devices': [{'id': 'R1', 'asn': 65001, 'peers': [peer(export)]}]}


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.initial = {'model': runner.prep.MODEL, 'options': runner.prep.OPTIONS,
                        'messages': [{'role': 'system', 'content': 'public prompt'},
                                     {'role': 'user', 'content': 'public input'}],
                        'format': choice.schema({'R1'}, [])}
        self.cid = 'dev_ebgp_prefix_02'
        runner.save(self.out / 'initial' / (self.cid + '.json'), self.initial)
        self.payloads = []
        self.guard = SimpleNamespace(measure=lambda p: {'within_budget': True, 'prompt_tokens': 1})
        self.public = {'task_group': 'ebgp_prefix', 'specification': {'bgp': {'advertise_hosts': []}}}
        self.base = {'R1': 'hostname R1\ninterface eth1\n ip address 10.0.0.1/30\nexit\n'}
        self.manifest = {'model_digest': runner.prep.DIGEST, 'options': runner.prep.OPTIONS}

    def trial(self, method):
        trial = {'key': self.cid + '--' + method + '--0', 'case_id': self.cid,
                 'task_group': 'ebgp_prefix', 'method': method, 'repeat': 0,
                 'records': [], 'seen': [], 'terminal': None}
        state = {'calls_started': 0, 'trajectories': {trial['key']: trial},
                 'restore': {'status': 'not_run'}, 'calibration': {}}
        return trial, state

    def client(self, values):
        values = iter(values)
        def chat(payload, timeout, path):
            self.payloads.append(deepcopy(payload))
            value = next(values)
            response = {'done': True, 'done_reason': 'stop', 'prompt_eval_count': 1, 'eval_count': 2,
                        'message': {'content': json.dumps(value)}}
            runner.save(path, response)
            return response, .1
        return SimpleNamespace(chat_once=chat, request=lambda p: ({'models': [{
            'digest': runner.prep.DIGEST, 'context_length': 12288}]}, 0))

    def call(self, trial, state, client):
        with patch.object(runner, 'load_public', return_value=(self.public, None, SimpleNamespace(nodes=[]), self.base)):
            return runner.attempt(self.out, trial, state, client, self.manifest, self.guard)

    def test_same_request_stops_without_model_call_for_A1_and_A2(self):
        for method in ('A1', 'A2'):
            with self.subTest(method=method):
                self.payloads.clear()
                trial, state = self.trial(method)
                client = self.client([wire()] * 3)
                self.assertTrue(self.call(trial, state, client))   # round 0: bad binding, rejected
                self.assertTrue(self.call(trial, state, client))   # round 1: first repair request
                self.assertEqual(len(self.payloads), 2)
                self.assertFalse(self.call(trial, state, client))  # round 2: identical request -> no call
                self.assertEqual(len(self.payloads), 2)
                self.assertEqual(state['calls_started'], 2)
                self.assertEqual(len(trial['records']), 2)
                self.assertEqual(trial['terminal'], 'stagnated')
                self.assertEqual(trial['status'], 'fail')
                event = runner.read(self.out / 'trials' / trial['key'] / 'round-2' / 'guard-stop.json')
                self.assertFalse(event['model_call'])
                self.assertEqual(event['first_sent_round'], 1)
                self.assertEqual(event['messages_sha256'], trial['records'][1]['messages_sha256'])
                self.assertEqual(runner.summarize(self.out, state, persist=False)['guard_stops'], 1)

    def test_changed_output_changes_request_and_is_still_called(self):
        trial, state = self.trial('A1')
        client = self.client([wire('GHOST'), wire('OTHER'), wire('THIRD')])
        for unused in range(3):
            self.assertTrue(self.call(trial, state, client))
        self.assertEqual(len(self.payloads), 3)
        self.assertNotIn('guard_stop', trial)
        hashes = [r['messages_sha256'] for r in trial['records']]
        self.assertEqual(len(set(hashes)), 3)

    def test_guard_does_not_read_budget_and_does_not_reset_it(self):
        trial, state = self.trial('A2')
        client = self.client([wire()] * 6)
        for unused in range(6):
            if trial['terminal']:
                break  # the runner loop stops at a terminal state
            self.call(trial, state, client)
        self.assertEqual(trial['terminal'], 'stagnated')
        self.assertLessEqual(state['calls_started'], 6)
        self.assertEqual(state['calls_started'], 2)

    def test_B1_is_one_call_and_never_guarded(self):
        trial, state = self.trial('B1')
        self.call(trial, state, self.client([wire()]))
        self.assertEqual(trial['terminal'], 'one_pass_complete')
        self.assertNotIn('guard_stop', trial)
        self.assertEqual(state['calls_started'], 1)

    def test_A2_names_undefined_ids_and_A1_receives_FAIL_only(self):
        for method in ('A1', 'A2'):
            trial, state = self.trial(method)
            self.payloads.clear()
            client = self.client([wire('GHOST', declared=('H1',)), wire('GHOST', declared=('H1',))])
            self.call(trial, state, client); self.call(trial, state, client)
            last = self.payloads[1]['messages'][-1]['content']
            if method == 'A1':
                self.assertEqual(last, 'FAIL')
            else:
                body = json.loads(last)
                rejected = body['last_rejected_attempt']
                self.assertEqual(rejected['declared_policy_ids'], ['H1'])
                self.assertEqual(rejected['undefined_bindings'],
                                 [{'path': '$.devices.0.peers.0.export', 'value': 'GHOST'}])
            first = self.payloads[0]
            second = self.payloads[1]
            self.assertEqual(first['options'], second['options'])
            self.assertEqual(first['format'], second['format'])

    def test_closed_v1_campaign_still_verifies(self):
        if not V1_RUN.is_dir():
            self.skipTest('closed v1 campaign not present')
        import run_fresh_choice_dev as old
        old.check(V1_RUN)


class HelperTest(unittest.TestCase):
    def test_undefined_bindings_and_enrichment(self):
        text = json.dumps(wire('all', declared=('A', 'B')))
        found = v2.undefined_bindings(text)
        self.assertEqual(found['declared_policy_ids'], ['A', 'B'])
        self.assertEqual([b['value'] for b in found['undefined_bindings']], ['all'])
        rejection = {'reason': 'codec_rejected', 'error': v2.UNDEFINED}
        self.assertEqual(v2.enrich_rejection(rejection, text)['declared_policy_ids'], ['A', 'B'])
        other = {'reason': 'codec_rejected', 'error': 'Duplicate peer address'}
        self.assertEqual(v2.enrich_rejection(other, text), other)
        self.assertIsNone(v2.enrich_rejection(None, text))
        self.assertIsNone(v2.undefined_bindings('{'))
        self.assertEqual(v2.enrich_rejection(rejection, '{'), rejection)
        self.assertEqual(v2.undefined_bindings(json.dumps(wire('none')))['undefined_bindings'], [])

    def test_A1_payload_ignores_enriched_rejection(self):
        initial = {'messages': [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'u'}], 'format': {}}
        rejection = dict(error=v2.UNDEFINED, undefined_bindings=[{'value': 'SECRET'}], reason='codec_rejected')
        a1, _ = flow.payload(initial, 'A1', 'own', {'status': 'fail', 'errors': []}, None, None, 'id', rejection)
        self.assertEqual(a1['messages'][-1]['content'], 'FAIL')
        self.assertNotIn('SECRET', json.dumps(a1['messages'][-1]))
        with self.assertRaises(ValueError):
            flow.payload(initial, 'B1', 'own', {}, None, None, 'id')

    def test_repeated_request_is_per_trajectory_and_method_neutral(self):
        trial = {'records': [{'round': 0, 'messages_sha256': 'a'}, {'round': 1, 'messages_sha256': 'b'}]}
        self.assertEqual(v2.repeated_request(trial, 'b'), {'round': 1, 'messages_sha256': 'b'})
        self.assertIsNone(v2.repeated_request(trial, 'c'))
        self.assertIsNone(v2.repeated_request({'records': []}, 'a'))

    def test_commitment_scope_marks_extension(self):
        scope = v2.commitment_scope('qwen2.5:7b-instruct-q4_K_M', 12288)
        self.assertEqual(scope['commitment'], 'extension_not_primary')
        self.assertEqual((scope['proposal_context'], scope['primary_actual_context'], scope['manifest_context']),
                         (4096, 8192, 12288))
        self.assertIn('none', scope['evaluation_use'])

    def test_guard_simulation_counts_only_repeats(self):
        def row(n, h, status='fail', i=10, o=5):
            return (n, Path('x'), {'messages_sha256': h, 'status': status, 'reason': 'codec_rejected',
                                   'metrics': {'input_tokens': i, 'output_tokens': o}})
        skipped, by = replay.guard_simulation({'t': [row(0, 'a'), row(1, 'b'), row(2, 'b'), row(3, 'b')],
                                               'u': [row(0, 'a'), row(1, 'b')]})
        self.assertEqual([s['round'] for s in skipped], [2, 3])
        self.assertEqual(dict(by), {'t': 2})


class PromptTest(unittest.TestCase):
    def test_v2_prompt_is_v1_plus_generic_binding_rule(self):
        old = (ROOT / 'prompts/bgp-fresh-host-source-v1.txt').read_text()
        new = (ROOT / 'prompts/bgp-fresh-host-source-v2.txt').read_text()
        self.assertTrue(new.startswith(old.split('Use explicit import')[0]))
        self.assertIn('exactly none or the id of a policy', new)
        self.assertGreater(len(new), len(old))
        added = '\n'.join(l for l in new.splitlines() if l not in old.splitlines())
        self.assertTrue(added)
        self.assertIsNone(re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b|\b\d{4,}\b|dev_|\bR\d+\b|\bH\d+\b', added))
        self.assertNotIn('oracle', new.lower()); self.assertNotIn('reference', new.lower())
        self.assertEqual(choice.VERSION, 'bgp-fresh-host-source-v1')  # schema/codec unchanged
        self.assertEqual(hashlib.sha256(old.encode()).hexdigest(),
                         hashlib.sha256((ROOT / 'prompts/bgp-fresh-host-source-v1.txt').read_bytes()).hexdigest())


class AblationTest(unittest.TestCase):
    def entries(self):
        return prep.dev_entries()

    def test_control_arm_with_v1_prompt_reproduces_closed_campaign_payloads(self):
        if not V1_RUN.is_dir():
            self.skipTest('closed v1 campaign not present')
        for entry in self.entries():
            cid = entry['case_id']
            built = prep.initial(cid, 'frr-system-v1', 'bgp-fresh-host-source-v1')
            self.assertEqual(built, json.loads((V1_RUN / 'initial' / (cid + '.json')).read_text()), cid)

    def test_treatment_differs_only_in_system_prompt_of_ablated_groups(self):
        for entry in self.entries():
            cid, group = entry['case_id'], entry['task_group']
            control = prep.initial(cid, prep.ARMS['control'])
            treatment = prep.initial(cid, prep.ARMS['treatment'])
            self.assertTrue(prep.only_system_prompt_differs(control, treatment), cid)
            self.assertEqual(control != treatment, group in prep.GROUPS, cid)
            self.assertEqual(control['options'], treatment['options'])
            self.assertEqual(control['messages'][1], treatment['messages'][1])
            self.assertEqual(control['model'], treatment['model'])

    def test_v4_prompt_hash_is_the_cataloged_one(self):
        catalog = json.loads((ROOT / 'prompts/variants.json').read_text())['variants']
        text = prep.initial('dev_ospf_02', prep.ARMS['treatment'])['messages'][0]['content']
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),
                         catalog['frr-system-v4-explicit-policy']['sha256'])
        self.assertIn('router ospf\n', text)

    def test_prepare_check_runner_prepare_and_drift(self):
        fake = SimpleNamespace(measure=lambda p: {'prompt_tokens': 100, 'within_budget': True})
        with tempfile.TemporaryDirectory() as name, patch.object(prep, 'CorrectedGuard', return_value=fake):
            out = Path(name) / 'prep'
            prep.prepare(out)
            prep.check(out)
            manifest = json.loads((out / 'manifest.json').read_text())
            self.assertEqual(manifest['commitment_scope']['commitment'], 'extension_not_primary')
            self.assertEqual((manifest['calls_started'], manifest['lab_deploys']), (0, 0))
            self.assertEqual(manifest['status'], 'offline_prepared_not_launched')
            self.assertEqual(set(manifest['initial_sha256']), {'control', 'treatment'})
            self.assertTrue(json.loads((out / 'token-budget.json').read_text())['initial_context']['control'])
            launch = Path(name) / 'launch'
            runner.prepare(launch, out, 'treatment')
            launched = runner.read(launch / 'manifest.json')
            self.assertEqual(launched['arm'], 'treatment')
            self.assertEqual(launched['frr_prompt'], 'frr-system-v4-explicit-policy')
            self.assertEqual(launched['frr_prompt'], manifest['ablation']['arms']['treatment'])
            self.assertEqual(launched['commitment_scope']['commitment'], 'extension_not_primary')
            self.assertEqual(runner.read(launch / 'state.json')['calls_started'], 0)
            runner.check(launch)  # source/input hashes of the new campaign verify
            self.assertEqual(len(launched['cases']), 8)
            self.assertEqual((launched['trajectories'], launched['max_calls']), (72, 312))
            subset = Path(name) / 'subset'
            runner.prepare(subset, out, 'treatment', {'ospf', 'path_regression', 'ebgp_prefix'})
            small = runner.read(subset / 'manifest.json')
            self.assertEqual((len(small['cases']), small['trajectories'], small['max_calls']), (6, 54, 234))
            self.assertNotIn('static', small['generated_groups'])
            self.assertEqual(runner.read(subset / 'state.json')['planned'], 54)
            self.assertEqual(sorted(p.name for p in (subset / 'initial').glob('*.json')),
                             sorted(p.name for p in (launch / 'initial').glob('*.json')))
            with self.assertRaises(RuntimeError):
                runner.prepare(launch, out, 'control')  # never overwrites
            payload = out / 'initial-control' / 'dev_ospf_02.json'
            payload.write_text(payload.read_text() + ' ')
            with self.assertRaises(RuntimeError):
                prep.check(out)


class InterfaceOrderPromptTest(unittest.TestCase):
    def test_v5_is_v4_plus_one_generic_ordering_sentence(self):
        v4 = (ROOT / 'prompts/frr-system-v4-explicit-policy.txt').read_text()
        v5 = (ROOT / 'prompts/frr-system-v5-interface-order.txt').read_text()
        added = [l for l in v5.splitlines() if l not in v4.splitlines()]
        self.assertEqual(len(added), 1)
        self.assertIn('interface block first', added[0])
        self.assertIsNone(re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b|dev_|\beth\d|\bR\d+\b', added[0]))
        request = prep.initial('dev_ospf_01', 'frr-system-v5-interface-order')
        self.assertEqual(request['messages'][0]['content'], v5)
        control = prep.initial('dev_ospf_01', 'frr-system-v1')
        self.assertTrue(prep.only_system_prompt_differs(control, request))


if __name__ == '__main__':
    unittest.main()


class TerminalRuleTest(unittest.TestCase):
    def test_definitive_tool_fail_is_not_unknown_environment_error(self):
        # Source-level guard (behavior needs the lab): insufficient_evidence blocks only when the tool status is not 'fail'.
        src = (Path(runner.__file__)).read_text()
        self.assertIn("row['reason'] == 'insufficient_evidence' and result['status'] != 'fail'", src)
