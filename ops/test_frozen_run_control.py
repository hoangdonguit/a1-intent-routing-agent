"""Real signals to disposable local test processes only, never experiment PIDs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('control', Path(__file__).with_name('frozen_run_control.py'))
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)


class PauseTests(unittest.TestCase):
    def test_resume_preserves_custom_generation_timeout(self):
        manifest={'split':'dev','methods':['B1'],'cases':['case1'],'repeats':1,
                  'input_mode':'vietnamese','prompt_selection':{'version':'frr-system-v1'},
                  'settings':{'options':{'num_ctx':12288,'num_predict':3072},'generation_timeout_seconds':900},
                  'reference_evidence':'refs','fault_evidence':'faults'}
        command=control.resume_command(Path('/tmp/run'),manifest)
        self.assertEqual(command[command.index('--generation-timeout')+1],'900')
        del manifest['settings']['generation_timeout_seconds']
        self.assertNotIn('--generation-timeout',control.resume_command(Path('/tmp/run'),manifest))
        manifest['timeouts_seconds']={'generation':600}
        command=control.resume_command(Path('/tmp/run'),manifest)
        self.assertEqual(command[command.index('--generation-timeout')+1],'600')
        manifest['settings']['generation_timeout_seconds']=0
        with self.assertRaises(ValueError):control.resume_command(Path('/tmp/run'),manifest)

    def test_system_python_controller_uses_pinned_python_for_startup_and_health(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);run=root/'run';run.mkdir()
            python=root/'runs/batfish-venv/bin/python';python.parent.mkdir(parents=True);python.touch()
            manifest={'split':'dev','cases':['case1'],'methods':['B1'],'repeats':2,
                      'input_mode':'vietnamese','prompt_selection':{'version':'frr-system-v4-explicit-policy'},
                      'settings':{'options':{'num_ctx':12288,'num_predict':3072}},
                      'reference_evidence':'refs','fault_evidence':'faults'}
            (run/'manifest.json').write_text(json.dumps(manifest))
            status={'safe_to_shutdown':True,'completed':1,'planned':2}
            with patch.object(control,'ROOT',root), patch.object(control.sys,'executable','/usr/bin/python3'), \
                 patch.object(control,'inspect',return_value=status), patch.object(control.subprocess,'run') as invoke, \
                 patch.object(control.subprocess,'Popen') as launch:
                invoke.return_value=subprocess.CompletedProcess([],0,stdout='pinned dependency imported',stderr='')
                child=launch.return_value.__enter__.return_value;child.stdout=[];child.wait.return_value=0
                self.assertEqual(control.resume(run),0)
                commands=[call.args[0] for call in invoke.call_args_list]
                self.assertEqual(len(commands),4)
                self.assertTrue(all(command[0]==str(python) for command in commands))
                self.assertIn('pybatfish',commands[0][-1])
                self.assertEqual(Path(commands[2][1]).name,'batfish_health.py')
                self.assertEqual(launch.call_args.args[0][0],str(python))

    def test_pause_at_health_gate_restores_and_does_not_start_next_trial(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root/'scripts'
            scripts.mkdir()
            health = scripts/'batfish_health.py'
            health.write_text('import time\ntime.sleep(4)\n')
            runner = scripts/'run_benchmark.py'
            runner.write_text('''import json,sys,time,subprocess
from pathlib import Path
r=Path(sys.argv[sys.argv.index('--out')+1]);d=r/'case1-B1-0';d.mkdir()
rows=[]
try:
 time.sleep(.3)
 row={'case_id':'case1','method':'B1','repeat':0,'status':'pass'}
 (d/'summary.json').write_text(json.dumps(row));rows.append(row)
 subprocess.run([sys.executable,str(Path(__file__).with_name('batfish_health.py')),'--query','--out',str(r/'health-case2/query')],check=True)
 (r/'case2-B1-0').mkdir()
finally:
 restore=r/'restored';restore.mkdir();(restore/'summary.json').write_text(json.dumps({'status':'pass'}))
 (r/'restore.json').write_text(json.dumps({'restored':str(restore)}))
 (r/'results.json').write_text(json.dumps(rows))
''')
            run = root/'run'
            run.mkdir()
            hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (runner, health)}
            (run/'manifest.json').write_text(json.dumps({'cases':['case1','case2'],'methods':['B1'],'repeats':1,'hashes':hashes}))
            with (root/'test.log').open('w') as log:
                proc = subprocess.Popen([sys.executable,str(runner),'--out',str(run)],cwd=root,stdout=log,stderr=subprocess.STDOUT)
                try:
                    deadline = time.monotonic()+5
                    while not (run/'case1-B1-0').exists() and time.monotonic()<deadline:
                        time.sleep(.01)
                    with patch.object(control,'ROOT',root):
                        result = control.stop(run, timeout=10)
                        self.assertEqual(result['state'],'STOPPED_SAFE')
                        self.assertTrue(result['safe_to_shutdown'])
                        self.assertEqual(result['completed'],1)
                        self.assertFalse((run/'case2-B1-0').exists())
                    proc.wait(timeout=5)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()

    def test_stale_restore_or_incomplete_trial_is_never_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);run=root/'run';run.mkdir()
            (run/'manifest.json').write_text(json.dumps({'cases':['case1'],'methods':['B1'],'repeats':1,'hashes':{}}))
            trial=run/'case1-B1-0';trial.mkdir()
            with patch.object(control,'ROOT',root):
                result=control.inspect(run)
                self.assertFalse(result['safe_to_shutdown'])
                self.assertEqual(len(result['incomplete_trials']),1)
                row={'case_id':'case1','method':'B1','repeat':0,'status':'pass'}
                restore=run/'restored';restore.mkdir();(restore/'summary.json').write_text(json.dumps({'status':'pass'}))
                (run/'restore.json').write_text(json.dumps({'restored':str(restore)}))
                (run/'results.json').write_text(json.dumps([row]))
                time.sleep(.02)
                (trial/'summary.json').write_text(json.dumps(row))
                self.assertFalse(control.inspect(run)['safe_to_shutdown'])


if __name__ == '__main__':
    unittest.main()
