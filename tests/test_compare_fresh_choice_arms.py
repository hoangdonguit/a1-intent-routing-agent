import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import compare_fresh_choice_arms as arms


def write_run(folder, statuses, planned=None):
    trajectories = {}
    for (case, method), values in statuses.items():
        for i, status in enumerate(values):
            key = f'{case}--{method}--{i}'
            trajectories[key] = {'key': key, 'case_id': case, 'task_group': 'static', 'method': method, 'repeat': i, 'status': status,
                                 'terminal': 'x', 'records': [{'round': 0, 'messages_sha256': 'm', 'options_sha256': 'o'}]}
    folder.mkdir()
    (folder / 'state.json').write_text(json.dumps({'planned': planned or len(trajectories), 'trajectories': trajectories}))
    return folder


class CompareArms(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_pools_runs_and_treats_E_as_not_passed(self):
        a = write_run(self.dir / 'a', {('c1', 'A2'): ['pass'], ('c2', 'A2'): ['pass']})
        b = write_run(self.dir / 'b', {('c1', 'A2'): ['environment_error'], ('c2', 'A2'): ['pass']})
        ref = write_run(self.dir / 'r', {('c1', 'A2'): ['fail'], ('c2', 'A2'): ['pass'], ('c3', 'A2'): ['pass']})
        row = arms.analyze({'N': [a, b], 'R': [ref]}, ['N:A2-R:A2'])['comparisons']['N:A2-R:A2']
        self.assertEqual(row['unpaired_cases'], ['c3'])
        self.assertEqual(row['round0_input']['identical_cases'], 2)
        static = row['scopes']['static']
        self.assertEqual((static['mean_diff'], static['better'], static['equal'], static['worse']), (0.25, 1, 1, 0))
        self.assertEqual(static['excluding_E']['mean_diff'], 0.5)

    def test_missing_method_and_unfinished_run_are_refused(self):
        done = write_run(self.dir / 'a', {('c1', 'A2'): ['pass']})
        open_run = write_run(self.dir / 'b', {('c1', 'A2'): ['pass']}, planned=3)
        with self.assertRaises(SystemExit):
            arms.analyze({'N': [done]}, ['N:A2-N:B1'])
        with self.assertRaises(SystemExit):
            arms.analyze({'N': [open_run]}, ['N:A2-N:A2'])

    def test_detour_matches_locked_split(self):
        split = json.loads((ROOT / 'data/extension/split-v1.json').read_text())['groups']
        for group in split.values():
            for case, expected in group['detour'].items():
                self.assertEqual(arms.case_detour(case), expected, case)


if __name__ == '__main__':
    unittest.main()
