"""Exercise the real flock boundary in a child health process without Docker/sudo."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('routing_remediation',Path(__file__).with_name('run_routing_remediation_lab.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class RemediationLockTest(unittest.TestCase):
    def test_health_query_works_under_parent_lock_but_start_conflicts(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'scripts').mkdir();output=root/'replay';output.mkdir()
            # A fixture preserving the real service CLI's locking boundary.
            (root/'scripts/batfish_health.py').write_text('''import argparse,fcntl
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--start',action='store_true');p.add_argument('--query',action='store_true');p.add_argument('--out');a=p.parse_args()
if a.start:
 f=(Path(__file__).resolve().parents[1]/'runs/experiment.lock').open('r')
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert a.query
Path(a.out).mkdir()
''')
            with r.acquire(root):
                broken=subprocess.run([r.sys.executable,str(root/'scripts/batfish_health.py'),'--start','--out',str(output/'old')],capture_output=True)
                self.assertNotEqual(0,broken.returncode)
                self.assertIn(b'BlockingIOError',broken.stderr)
                with patch.object(r,'ROOT',root):r.health_under_lock(output)
                self.assertTrue((output/'health').is_dir())
                # Query must not release the parent's lock either.
                with self.assertRaisesRegex(RuntimeError,'Another experiment'):r.acquire(root)
            with r.acquire(root):pass

    def test_health_failure_is_not_suppressed(self):
        with patch.object(r.subprocess,'run',side_effect=subprocess.CalledProcessError(2,['health'])):
            with self.assertRaises(subprocess.CalledProcessError):r.health_under_lock(Path('/tmp/not-created'))

if __name__=='__main__':unittest.main()
