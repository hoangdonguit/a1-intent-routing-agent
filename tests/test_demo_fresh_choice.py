import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import demo_fresh_choice as demo  # noqa: E402


class DemoTest(unittest.TestCase):
    def test_replay_shows_errors_and_route_change(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            recs = []
            for i, (route, status) in enumerate([('10.0.12.2', 'fail'), ('10.0.13.2', 'pass')]):
                rd = d / f'r{i}'
                (rd / 'configs').mkdir(parents=True)
                (rd / 'configs' / 'R1.conf').write_text(f'hostname R1\nip route 192.168.2.0/24 {route}\n')
                errs = [{'tool': 'batfish_verifier', 'device': 'H1', 'property': 'path', 'expected': 'A', 'observed': 'B'}] if status == 'fail' else []
                (rd / 'result.json').write_text(json.dumps({'status': status, 'errors': errs}))
                recs.append({'round': i, 'status': status, 'reason': status, 'directory': str(rd)})
            (d / 'state.json').write_text(json.dumps({'trajectories': {'x--A2--0': {
                'case_id': 'none', 'method': 'A2', 'status': 'pass', 'terminal': 'repaired_pass', 'records': recs}}}))
            text = demo.replay(d, 'x--A2--0')
        self.assertIn('NO NEW GENERATION'.lower(), text.lower())
        self.assertIn('error batfish_verifier H1 path', text)
        self.assertIn('R1 - ip route 192.168.2.0/24 10.0.12.2', text)
        self.assertIn('R1 + ip route 192.168.2.0/24 10.0.13.2', text)


if __name__ == '__main__':
    unittest.main()
