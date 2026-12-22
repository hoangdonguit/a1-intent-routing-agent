"""Runner guards without Docker, model generation, or historical run writes."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('object_study', ROOT / 'ops/bgp_object_study.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


class StudyGuardsTest(unittest.TestCase):
    def manifest(self, out):
        (out / 'manifest.json').write_text(json.dumps({'files': {}, 'controls': []}))
        (out / 'manifest.sha256').write_text(study.sha(out / 'manifest.json'))
        (out / 'state.json').write_text(json.dumps({'inflight': 'uncertain call'}))

    def test_manifest_change_detected_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.manifest(out)
            study.checked(out)
            (out / 'manifest.json').write_text('{}')
            with self.assertRaisesRegex(RuntimeError, 'Manifest changed'):
                study.checked(out)

    def test_interrupted_call_never_retried_or_restored(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.manifest(out)
            with patch.object(study.os, 'geteuid', return_value=0), patch.object(study, 'acquire') as lock:
                with self.assertRaisesRegex(RuntimeError, 'Interrupted step'):
                    study.run(out, False, 2)
                lock.assert_not_called()

    def test_lock_rejection_does_not_run_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.manifest(out)
            (out / 'state.json').write_text('{}')
            with patch.object(study.os, 'geteuid', return_value=0), \
                 patch.object(study, 'acquire', side_effect=RuntimeError('busy')), \
                 patch.object(study.subprocess, 'run') as command:
                with self.assertRaisesRegex(RuntimeError, 'busy'):
                    study.run(out, True, 2)
                command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
