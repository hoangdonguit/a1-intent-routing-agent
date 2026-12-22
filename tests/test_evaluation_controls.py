"""Controls failure must preserve evidence, skip faults and attempt both restores."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import evaluation_controls as controls

class EvaluationControlsTests(unittest.TestCase):
    def test_failed_reference_skips_faults_and_restores_both_labs(self):
        commands=[]
        def invoke(argv,**kwargs):
            commands.append(argv)
            return SimpleNamespace(returncode=1 if Path(argv[1]).name=='benchmark_lab.py' else 0)
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'new-run'
            with patch.object(sys,'argv',['controls','--out',str(out)]),patch.object(controls.v.lab,'require_root'),patch.object(controls,'check_other_runners'),patch.object(controls,'check_dependencies'),patch.object(controls,'protected',return_value={}),patch.object(controls,'code_hashes',return_value={}),patch.object(controls.subprocess,'run',side_effect=invoke):
                self.assertEqual(controls.main(),2)
            summary=json.loads((out/'summary.json').read_text())
            self.assertEqual(summary['status'],'blocked')
            self.assertIn('Reference verification failed',summary['first_error'])
            self.assertEqual([Path(c[1]).name for c in commands],['benchmark_lab.py','six_lab.py','lab.py'])
            self.assertEqual([r['exit_code'] for r in summary['restore']],[0,0])
            self.assertTrue((out/'references.log').is_file())
