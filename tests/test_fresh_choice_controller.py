from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
import run_fresh_choice_dev as runner
from a1_intent_routing import fresh_choice_controller as flow
from a1_intent_routing import bgp_fresh_choice as choice
from a1_intent_routing import bgp_patch_acceptance as admission
from a1_intent_routing import bgp_object_transaction as atomic


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.wire = {'version': choice.VERSION, 'policies': [],
                     'source_router_for_host_lan': {},
                     'devices': [{'id': 'R1', 'asn': 65001, 'peers': []}]}
        self.ir = {'version': 'bgp-plan-v1', 'policies': [],
                   'devices': [{'id': 'R1', 'asn': 65001, 'peers': [], 'originate': []}]}
        self.initial = {'model': runner.inputs.MODEL, 'options': runner.inputs.OPTIONS,
                        'messages': [{'role': 'system', 'content': 'public prompt'},
                                     {'role': 'user', 'content': 'public input'}],
                        'format': choice.schema({'R1'}, [])}
        self.cid = 'dev_ebgp_prefix_02'
        runner.save(self.out / 'initial' / (self.cid + '.json'), self.initial)
        self.trial = {'key': self.cid + '--A2--0', 'case_id': self.cid,
                      'task_group': 'ebgp_prefix', 'method': 'A2', 'repeat': 0,
                      'records': [], 'seen': [], 'terminal': None}
        self.state = {'calls_started': 0, 'trajectories': {self.trial['key']: self.trial},
                      'restore': {'status': 'not_run'}, 'calibration': {}}
        self.manifest = {'model_digest': runner.inputs.DIGEST, 'options': runner.inputs.OPTIONS}
        self.payloads = []; self.grade_calls = 0
        self.guard = SimpleNamespace(measure=lambda p: {'within_budget': True, 'prompt_tokens': 1})
        self.public = {'task_group': 'ebgp_prefix', 'specification': {'bgp': {'advertise_hosts': []}}}
        self.base = {'R1': 'hostname R1\ninterface eth1\n ip address 10.0.0.1/30\nexit\n'}

    def client(self, values):
        values = iter(values)
        def chat(payload, timeout, path):
            self.payloads.append(deepcopy(payload))
            value = next(values)
            response = {'done': True, 'done_reason': 'stop', 'prompt_eval_count': 1,
                        'eval_count': 2, 'message': {'content': value if isinstance(value, str) else json.dumps(value)}}
            runner.save(path, response)
            return response, .1
        return SimpleNamespace(chat_once=chat, request=lambda p: ({'models': [{
            'digest': runner.inputs.DIGEST, 'context_length': 12288}]}, 0))

    def grade(self, cid, ir, d):
        self.grade_calls += 1
        fixed = ir['devices'][0]['asn'] == 65002
        checks = [{'tool': 'lab_ping_tester', 'device': 'R1', 'property': 'target',
                   'property_id': 'target', 'status': 'pass' if fixed else 'fail',
                   'expected': True, 'observed': fixed, 'quality': 'verified'},
                  {'tool': 'lab_ping_tester', 'device': 'R1', 'property': 'preserve',
                   'property_id': 'preserve', 'status': 'pass', 'expected': True,
                   'observed': True, 'quality': 'verified'}]
        result = {'status': 'pass' if fixed else 'fail', 'reports': [{
            'tool': 'lab_ping_tester', 'status': 'pass' if fixed else 'fail',
            'checks': checks, 'errors': [c for c in checks if c['status'] == 'fail']}]}
        runner.save(d / 'result.json', result)
        observations = {admission.property_key('same', c['tool'], c): c for c in checks}
        frame = admission.seal({'scope': 'same', 'ir_sha256': admission.ir_hash(ir),
            'grader_status': result['status'], 'full_pass': fixed, 'observations': observations,
            'blocked': [], 'files': {str(d / 'result.json'): runner.sha(d / 'result.json')},
            'result': str(d / 'result.json')})
        return result, frame

    def call(self, client):
        with patch.object(runner, 'load_public', return_value=(self.public, None, SimpleNamespace(nodes=[]), self.base)), \
             patch.object(runner.bgp, 'grade', side_effect=self.grade):
            return runner.attempt(self.out, self.trial, self.state, client, self.manifest, self.guard)

    def test_fresh_fail_atomic_feedback_fullpass(self):
        patch_value = {'version': atomic.VERSION, 'actions': [
            {'op': 'set_asn', 'device_id': 'R1', 'asn': 65002}]}
        client = self.client([self.wire, patch_value])
        self.call(client); self.call(client)
        self.assertEqual(self.trial['terminal'], 'repaired_pass')
        self.assertEqual(self.trial['status'], 'pass')
        self.assertEqual(self.state['calls_started'], 2)
        self.assertEqual(self.grade_calls, 2)
        self.assertTrue(self.trial['records'][1]['promote'])
        self.assertNotIn('parent', self.payloads[0]['messages'][1]['content'])

    def test_conflicting_patch_keeps_parent_and_next_payload_bound_to_it(self):
        duplicate = {'version': atomic.VERSION, 'actions': [
            {'op': 'set_originate', 'device_id': 'R1', 'prefixes': []},
            {'op': 'set_originate', 'device_id': 'R1', 'prefixes': ['192.0.2.0/24']}]}
        client = self.client([self.wire, duplicate])
        self.call(client); before = deepcopy(self.trial['parent']); self.call(client)
        self.assertEqual(self.trial['parent'], before)
        self.assertEqual(self.grade_calls, 1)
        self.assertEqual(self.state['calls_started'], 2)
        self.assertEqual(self.trial['records'][-1]['reason'], 'codec_rejected')
        request, binding, parent, _ = runner.next_payload(self.initial, self.trial, self.public, None, self.base)
        self.assertEqual(binding['parent_sha256'], before['ir_sha256'])
        self.assertIn('codec_rejected', request['messages'][-1]['content'])
        self.assertEqual(admission.ir_hash(parent), before['ir_sha256'])

    def test_noop_saved_no_deploy_and_stagnates(self):
        value = {'version': atomic.VERSION, 'actions': [
            {'op': 'set_asn', 'device_id': 'R1', 'asn': 65001}]}
        client = self.client([self.wire, value])
        self.call(client); before = deepcopy(self.trial['parent']); self.call(client)
        self.assertEqual(self.trial['parent'], before)
        self.assertEqual(self.trial['terminal'], 'stagnated')
        self.assertEqual(self.grade_calls, 1)
        self.assertTrue((Path(self.trial['records'][-1]['directory']) / 'patch.json').is_file())

    def test_regression_is_rejected_by_real_guard(self):
        self.call(self.client([self.wire]))
        parent, before = flow.load_checkpoint(self.trial['parent'])
        after = deepcopy(before)
        after['ir_sha256'] = 'different'
        for key, observation in after['observations'].items():
            observation['status'] = 'pass' if observation['property'] == 'target' else 'fail'
        after = admission.seal(after)
        _, decision = flow.admit(before, after)
        self.assertEqual(decision['reason'], 'regression')
        self.assertFalse(decision['promote'])
        self.assertEqual(flow.load_checkpoint(self.trial['parent'])[0], parent)

    def test_A1_cannot_receive_guard_or_detailed_feedback(self):
        self.trial['method'] = 'A1'
        self.call(self.client([self.wire]))
        parent, frame = flow.load_checkpoint(self.trial['parent'])
        request, _ = flow.payload(self.initial, 'A1', 'OWN', {'status': 'fail', 'errors': ['SECRET']},
                                  parent, frame, 'id', {'reason': 'SECRET'})
        self.assertEqual(request['messages'][-1]['content'], 'FAIL')
        self.assertNotIn('SECRET', json.dumps(request))
        a2, _ = flow.payload(self.initial, 'A2', 'OWN', {'status': 'fail', 'reports': [], 'errors': []}, parent, frame, 'id')
        self.assertEqual(request['format'], a2['format'])
        self.assertEqual(request['options'], a2['options'])

    def test_invalid_output_counts_without_bootstrapping_parent(self):
        self.call(self.client(['{']))
        self.assertNotIn('parent', self.trial)
        self.assertEqual(self.grade_calls, 0)
        self.assertEqual(self.state['calls_started'], 1)
        self.assertEqual(self.trial['records'][0]['status'], 'fail')

    def test_B1_ends_after_one_failed_call(self):
        self.trial['method'] = 'B1'
        self.call(self.client([self.wire]))
        self.assertEqual(self.trial['terminal'], 'one_pass_complete')
        self.assertEqual(self.state['calls_started'], 1)

    def test_unknown_evidence_never_promoted(self):
        self.call(self.client([self.wire]))
        _, before = flow.load_checkpoint(self.trial['parent'])
        after = deepcopy(before); after['ir_sha256'] = 'different'; after['grader_status'] = 'environment_error'
        after['full_pass'] = False; after['blocked'] = ['coverage']
        for obs in after['observations'].values():
            obs['quality'] = 'coverage_or_infrastructure'
        _, decision = flow.admit(before, admission.seal(after))
        self.assertFalse(decision['promote']); self.assertEqual(decision['reason'], 'insufficient_evidence')

    def test_parent_tamper_detected(self):
        self.call(self.client([self.wire]))
        p = Path(self.trial['parent']['ir']); value = runner.read(p)
        value['devices'][0]['asn'] = 5; runner.save(p, value)
        with self.assertRaises(ValueError): flow.load_checkpoint(self.trial['parent'])

    def test_non_bgp_uses_completed_response_parser(self):
        self.public = {'task_group': 'static'}
        self.initial['format'] = {'type': 'object', 'properties': {'configs': {'type': 'object'}}}
        runner.save(self.out / 'initial' / (self.cid + '.json'), self.initial)
        with patch.object(runner, 'evaluate', return_value={'status': 'pass', 'reports': []}):
            self.call(self.client([{'configs': self.base}]))
        self.assertEqual(self.trial['status'], 'pass')
        self.assertEqual(self.trial['terminal'], 'initial_pass')

    def test_interrupted_attempt_consumed_without_parent_change(self):
        self.call(self.client([self.wire]))
        checkpoint = deepcopy(self.trial['parent'])
        event = {'phase': 'generation', 'key': self.trial['key'], 'round': 1,
                 'directory': str(self.out / 'partial'), 'parent_sha256': checkpoint['ir_sha256']}
        (self.out / 'partial').mkdir(); self.state['inflight'] = event; self.state['calls_started'] += 1
        self.state['restore'] = {'status': 'pending'}; runner.save(self.out / 'state.json', self.state)
        from contextlib import nullcontext
        with patch.object(runner, 'check'), patch.object(runner.os, 'geteuid', return_value=0), \
             patch.object(runner, 'acquire', return_value=nullcontext()), patch.object(runner, 'clean'):
            runner.recover(self.out)
        state = runner.read(self.out / 'state.json'); trial = state['trajectories'][self.trial['key']]
        self.assertEqual(state['calls_started'], 2)
        self.assertEqual(trial['parent'], checkpoint)
        self.assertEqual(trial['status'], 'environment_error')
        self.assertEqual(trial['terminal'], 'interrupted_attempt_retained')
        self.assertFalse(state.get('inflight'))
        self.assertEqual(state['restore']['status'], 'pass')

    def test_status_is_read_only_for_root_owned_run_files(self):
        runner.save(self.out / 'state.json', self.state)
        with patch.object(runner, 'summarize', wraps=runner.summarize) as summary, patch('builtins.print'):
            runner.status(self.out)
        self.assertFalse(summary.call_args.kwargs['persist'])
        self.assertFalse((self.out / 'summary.json').exists())

    def test_restore_runs_if_health_fails_before_generation(self):
        from contextlib import nullcontext
        runner.save(self.out / 'state.json', self.state)
        logs = []
        with patch.object(runner, 'check', return_value={}), \
             patch.object(runner.os, 'geteuid', return_value=0), \
             patch.object(runner, 'acquire', return_value=nullcontext()), \
             patch.object(runner.subprocess, 'run', side_effect=RuntimeError('health failed')), \
             patch.object(runner, 'clean', side_effect=lambda path: logs.append(path.name)):
            with self.assertRaises(RuntimeError): runner.execute(self.out, 'run', 312)
        state = runner.read(self.out / 'state.json')
        self.assertEqual(logs, ['restore.log'])
        self.assertEqual(state['calls_started'], 0)
        self.assertEqual(state['restore']['status'], 'pass')

    def test_controller_does_not_restore_if_project_lock_is_held(self):
        with patch.object(runner, 'check', return_value={}), \
             patch.object(runner.os, 'geteuid', return_value=0), \
             patch.object(runner, 'acquire', side_effect=RuntimeError('locked')), \
             patch.object(runner, 'clean') as clean:
            with self.assertRaises(RuntimeError): runner.execute(self.out, 'run', 312)
        clean.assert_not_called()

    def test_repair_budget_is_not_reset_by_codec_failures(self):
        client = self.client(['{'] * 6)
        for unused in range(6): self.call(client)
        self.assertEqual(self.state['calls_started'], 6)
        self.assertEqual(self.trial['terminal'], 'repair_budget_exhausted')
        self.assertEqual(self.grade_calls, 0)

    def test_verifier_valueerror_is_environment_not_model_error(self):
        with patch.object(runner, 'load_public', return_value=(self.public, None, SimpleNamespace(nodes=[]), self.base)), \
             patch.object(runner.bgp, 'grade', side_effect=ValueError('verifier parsing failed')):
            runner.attempt(self.out, self.trial, self.state, self.client([self.wire]), self.manifest, self.guard)
        self.assertEqual(self.trial['status'], 'environment_error')
        self.assertEqual(self.trial['terminal'], 'operation_blocked')
        self.assertEqual(self.state['calls_started'], 1)
        self.assertNotIn('parent', self.trial)
        self.assertNotIn('inflight', self.state)
