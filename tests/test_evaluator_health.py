"""Operational regression tests: stop before generation or after first BF outage."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'src'))
import run_benchmark as runner
from a1_intent_routing.evaluator_health import batfish_incident, require_batfish


class HealthTests(unittest.TestCase):
    def test_timeout_is_evidenced_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d, patch('a1_intent_routing.evaluator_health.subprocess.run',side_effect=subprocess.TimeoutExpired('probe',45)):
            out=Path(d)/'health'
            with self.assertRaisesRegex(RuntimeError,'stop before another generation'):
                require_batfish(ROOT,out)
            self.assertIsNone(json.loads((out/'command.json').read_text())['exit_code'])

    def test_parser_coverage_and_disagreement_are_not_transport_outage(self):
        for property in ('parse_warnings','initIssues'):
            self.assertIsNone(batfish_incident({'evaluation':{'checks':[{'property':property,'status':'environment_error'}]}}))
        self.assertIsNone(batfish_incident({'evaluation':{'disagreements':[{'property_id':'traffic:0:path'}]}}))
        self.assertIsNotNone(batfish_incident({'evaluation':{'reports':[{'checks':[{'property':'batfish_environment','status':'environment_error'}]}]}}))

    def campaign(self, preflight_failure):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'run';refs=root/'references'
            ids=['evaluation_static_01','evaluation_static_02']
            for cid in ids:
                p=refs/cid;p.mkdir(parents=True)
                (p/'result.json').write_text(json.dumps({'status':'pass','reports':[{'tool':x} for x in ('syntax_checker','batfish_verifier','lab_ping_tester')]}))
            faults=root/'faults.json';faults.write_text(json.dumps({'split':'evaluation','entries':[{'case_id':c} for c in ids],'all_assertions_pass':True,'coverage':['syntax','batfish','lab']}))
            commands=[]
            def run(argv, **kwargs):
                commands.append(argv)
                if Path(argv[1]).name=='synet_pilot.py':
                    target=Path(argv[argv.index('--out')+1]);target.mkdir()
                    (target/'record.json').write_text(json.dumps({'method':'B0','status':'verification_pending','total_seconds':1}))
                return SimpleNamespace(returncode=0)
            ev={'status':'environment_error','checks':[{'property':'batfish_environment','status':'environment_error','observed':'Connection refused'}]}
            argv=['runner','--split','evaluation','--method','B0','--case',*ids,'--repeat','1','--input-mode','structured','--reference-evidence',str(refs),'--fault-evidence',str(faults),'--out',str(out)]
            with patch.object(sys,'argv',argv),patch.object(runner,'acquire',return_value=MagicMock()),patch.object(runner.v.lab,'require_root'),patch.object(runner,'OllamaClient') as client,patch.object(runner,'require_batfish',side_effect=RuntimeError('down') if preflight_failure else None),patch.object(runner.subprocess,'run',side_effect=run),patch.object(runner,'evaluate',return_value=ev) as evaluate,patch.object(runner.pilot,'clean_base',return_value=str(root/'restore')):
                self.assertEqual(runner.main(),2)
                self.assertFalse(client.return_value.chat_once.called)
                self.assertEqual(evaluate.call_count,0 if preflight_failure else 1)
            records=json.loads((out/'results.json').read_text())
            self.assertEqual(len(records),0 if preflight_failure else 1)
            self.assertFalse((out/'evaluation_static_02-B0-0').exists())
            self.assertEqual(json.loads((out/'infrastructure-stop.json').read_text())['stage'],'before_trial' if preflight_failure else 'after_trial')
            self.assertTrue((out/'restore.json').exists())
            self.assertEqual(sum(Path(c[1]).name=='synet_pilot.py' for c in commands),0 if preflight_failure else 1)

    def test_down_on_start_creates_no_trial_and_no_generation(self):
        self.campaign(True)

    def test_mid_trial_outage_stops_before_second_trial_and_preserves_env(self):
        self.campaign(False)

    def test_resume_skips_complete_trial_then_probes_before_pending_trial(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'run';refs=root/'refs';ids=['evaluation_static_01','evaluation_static_02']
            for cid in ids:
                p=refs/cid;p.mkdir(parents=True);(p/'result.json').write_text(json.dumps({'status':'pass','reports':[{'tool':t} for t in ('syntax_checker','batfish_verifier','lab_ping_tester')]}))
            fault=root/'fault.json';fault.write_text(json.dumps({'split':'evaluation','entries':[{'case_id':c} for c in ids],'all_assertions_pass':True,'coverage':['syntax','batfish','lab']}))
            argv=[str(ROOT/'scripts/run_benchmark.py'),'--split','evaluation','--method','B0','--case',*ids,'--repeat','1','--input-mode','structured','--reference-evidence',str(refs),'--fault-evidence',str(fault),'--out',str(out)]
            result=subprocess.run([sys.executable,*argv,'--manifest-only'],capture_output=True,text=True,timeout=20);self.assertEqual(result.returncode,0,result.stderr)
            seed=out/'evaluation_static_01-B0-0';seed.mkdir();original={'status':'environment_error','method':'B0','case_id':ids[0],'repeat':0};(seed/'summary.json').write_text(json.dumps(original))
            with patch.object(sys,'argv',argv+['--resume']),patch.object(runner,'acquire',return_value=MagicMock()),patch.object(runner.v.lab,'require_root'),patch.object(runner,'OllamaClient') as client,patch.object(runner,'require_batfish',side_effect=RuntimeError('API down')) as probe,patch.object(runner.subprocess,'run') as commands,patch.object(runner.pilot,'clean_base',return_value=str(root/'restore')):
                self.assertEqual(runner.main(),2);self.assertEqual(probe.call_count,1);self.assertFalse(client.return_value.chat_once.called)
                self.assertEqual(len(commands.call_args_list),1)  # finally six destroy only
            self.assertEqual(json.loads((out/'results.json').read_text()),[original]);self.assertFalse((out/'evaluation_static_02-B0-0').exists())
            self.assertEqual(json.loads((out/'infrastructure-stop.json').read_text())['case_id'],ids[1])
