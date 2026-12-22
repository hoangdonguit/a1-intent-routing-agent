"""Lab replay lifecycle guards, no real Docker or model calls."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops'))
spec = importlib.util.spec_from_file_location('pair_lab', ROOT / 'ops/replay_bgp_7b_pair.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class PairLabGuardsTest(unittest.TestCase):
    def test_no_changed_candidate_does_not_touch_lab(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'state.json').write_text(json.dumps({'completed': {}}))
            with patch.object(lab, 'OUT', out), patch.object(lab, 'checked', return_value={'entries': []}), \
                 patch.object(lab, 'acquire') as lock:
                lab.run()
                lock.assert_not_called()

    def test_inflight_or_rejected_lock_never_cleanup(self):
        for inflight in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                state = {'completed': {}}
                if inflight:
                    state['inflight'] = 'A1'
                (out / 'state.json').write_text(json.dumps(state))
                with patch.object(lab, 'OUT', out), \
                     patch.object(lab, 'checked', return_value={'entries': [{'method': 'A1'}]}), \
                     patch.object(lab.os, 'geteuid', return_value=0), \
                     patch.object(lab, 'acquire', side_effect=RuntimeError('busy')) as lock, \
                     patch.object(lab.subprocess, 'run') as command:
                    with self.assertRaises(RuntimeError):
                        lab.run()
                    command.assert_not_called()
                    if inflight:
                        lock.assert_not_called()


if __name__ == '__main__':
    unittest.main()
