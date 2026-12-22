"""Controller tests use fake API/grading, not claims of live lab acceptance."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
spec = importlib.util.spec_from_file_location('hybrid_runner_test', ROOT / 'ops/run_dev_hybrid.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        (self.out / 'initial').mkdir()
        self.cid = 'dev_static_01'
        self.request = dict(model=r.contract.MODEL, options=r.contract.OPTIONS,
                            messages=[{'role': 'system', 'content': 'fixed'}, {'role': 'user', 'content': 'public'}])
        r.save(self.out / 'initial' / (self.cid + '.json'), self.request)

    def test_pause_resume_preserves_one_pass_and_literal_feedback(self):
        state = {'trajectories': {}}
        payloads = []
        def chat(payload, timeout, raw):
            payloads.append(payload)
            value = dict(done=True, done_reason='stop', prompt_eval_count=1, eval_count=2,
                         message={'content': json.dumps({'configs': {'R1': 'hostname R1\n'}})})
            r.save(raw, value)
            return value, 0.01
        client = SimpleNamespace(chat_once=chat, request=lambda *a: ({'models': [dict(
            digest=r.contract.MODEL_DIGEST, context_length=12288)]}, 0))
        guard = SimpleNamespace(measure=lambda payload: {'within_budget': True, 'prompt_tokens': 1})
        with patch.object(r, 'OUT', self.out), patch.object(r, 'cases', return_value=[{'case_id': self.cid}]), \
             patch.object(r, 'load_public', return_value=({'task_group': 'static'}, None, None, {'R1': 'base'})), \
             patch.object(r, 'OllamaClient', return_value=client), patch.object(r, 'verify_model'), \
             patch.object(r, 'CorrectedGuard', return_value=guard), \
             patch.object(r, 'evaluate', return_value={'status': 'fail', 'reports': [], 'errors': [{'observed': 'DETAIL'}]}):
            r.trials(state, 2)
            self.assertEqual(len(payloads), 2)
            self.assertEqual(state['trajectories'][self.cid+'--B1--0']['terminal'], 'one_pass_complete')
            self.assertIsNone(state['trajectories'][self.cid+'--A1--0']['terminal'])
            r.trials(state, 1)
        self.assertEqual(payloads[0], payloads[1])
        self.assertEqual(payloads[2]['messages'][-1], {'role': 'user', 'content': 'FAIL'})
        self.assertEqual(state['trajectories'][self.cid+'--A1--0']['terminal'], 'stagnated')
        self.assertEqual(len(state['trajectories'][self.cid+'--B1--0']['records']), 1)
        self.assertNotIn('inflight', state)

    def test_freeze_rejects_unvalidated_controls(self):
        r.save(self.out / 'state.json', {'calibration': {}, 'restore': {'status': 'pass'}})
        with patch.object(r, 'OUT', self.out), patch.object(r, 'checked'):
            with self.assertRaisesRegex(RuntimeError, 'all8 positive'):
                r.freeze()

    def test_lock_rejection_does_not_restore_someone_elses_lab(self):
        with patch.object(sys, 'argv', ['runner', 'run', '--out', str(self.out)]), \
             patch.object(r, 'checked'), patch.object(r.os, 'geteuid', return_value=0), \
             patch.object(r, 'acquire', side_effect=RuntimeError('busy')), patch.object(r, 'restore') as restore:
            with self.assertRaisesRegex(RuntimeError, 'busy'):
                r.main()
            restore.assert_not_called()
