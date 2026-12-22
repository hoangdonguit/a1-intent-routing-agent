"""Replay must reject changed saved inputs before mutating a lab."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('saved_dev_lab', ROOT/'scripts/replay_saved_dev_lab.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ReplayPlanTests(unittest.TestCase):
    def test_changed_candidate_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate = Path(folder)/'R1.conf'
            candidate.write_text('hostname R1\n')
            plan = {'source_sha256': {str(candidate): module.sha(candidate)}, 'entries': []}
            self.assertEqual(module.validate(plan), [])
            candidate.write_text('hostname R2\n')
            with self.assertRaisesRegex(RuntimeError, 'Frozen replay input changed'):
                module.validate(plan)

    def test_missing_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = {'source_sha256': {str(Path(folder)/'missing.conf'): '0'*64}, 'entries': []}
            with self.assertRaises(FileNotFoundError):
                module.validate(plan)

    def test_expected_environment_stop_records_cause_and_restores_without_traceback(self):
        from contextlib import nullcontext,redirect_stdout
        from io import StringIO
        import json
        from unittest.mock import patch,MagicMock
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'new-replay'
            entries=[{'case_id':'dev_ebgp_prefix_01','label':'first','configs':'saved'},
                     {'case_id':'dev_ebgp_prefix_02','label':'second','configs':'saved'}]
            result={'status':'environment_error','reports':[{'tool':'lab_ping_tester','status':'fail'},
                    {'tool':'batfish_verifier','status':'pass'}],'disagreements':[{'property_id':'prefix'}], 'errors':[]}
            with patch.object(sys,'argv',['replay','run','--plan','plan.json','--out',str(out)]), \
                 patch.object(module,'read',return_value={}),patch.object(module,'validate',return_value=entries), \
                 patch.object(module,'acquire',return_value=nullcontext()), \
                 patch.object(module,'evaluate',return_value=result) as evaluate, \
                 patch.object(module.v.lab,'require_root'),patch.object(module.v.lab,'Session',return_value=MagicMock()), \
                 patch.object(module.v.lab,'destroy'),patch.object(module.v.lab,'deploy'), \
                 patch.object(module.subprocess,'run'),redirect_stdout(StringIO()):
                self.assertEqual(module.main(),2)
            self.assertEqual(evaluate.call_count,1)
            self.assertEqual(json.loads((out/'summary.json').read_text())['restore'],'pass')
            stop=json.loads((out/'stop-reason.json').read_text())
            self.assertEqual(stop['unattempted'],['second'])
            self.assertEqual(stop['disagreements'],1)
