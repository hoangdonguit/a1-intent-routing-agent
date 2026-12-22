import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import metrics_fresh_choice as mf  # noqa: E402


def rec(rnd, status, reason, syntax, tokens=(10, 5), resp=True):
    r = {'round': rnd, 'status': status, 'reason': reason, 'rendered_frr_syntax_status': syntax,
         'metrics': {'input_tokens': tokens[0], 'output_tokens': tokens[1], 'api_total_seconds': 2.0},
         'tool_seconds': 1.0, 'elapsed_seconds': 3.5}
    if resp:
        r['raw_response_sha256'] = 'x'
    return r


class MetricsTest(unittest.TestCase):
    def test_counts(self):
        trajs = {
            'c--B1--0': {'task_group': 'static', 'method': 'B1', 'status': 'fail', 'terminal': 'one_pass_complete',
                         'records': [rec(0, 'fail', 'fail', 'pass')]},
            'c--A2--0': {'task_group': 'static', 'method': 'A2', 'status': 'pass', 'terminal': 'repaired_pass',
                         'records': [rec(0, 'fail', 'codec_rejected', None), rec(1, 'pass', 'pass', 'pass', (None, None))]},
            'c--A1--0': {'task_group': 'static', 'method': 'A1', 'status': 'environment_error', 'terminal': 'x',
                         'records': [rec(0, 'fail', 'fail', 'pass'), rec(1, 'fail', 'cycle', None),
                                     rec(2, 'environment_error', 'operation_blocked', None, resp=False)]},
        }
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'state.json').write_text(json.dumps({'planned': 3, 'trajectories': trajs}))
            m = mf.metrics(d)
        a2 = m['by_group']['static']['A2']
        self.assertEqual(a2['syntax_validity']['round0_valid'], 0)
        self.assertEqual(a2['syntax_validity']['unique_generations'], 2)
        self.assertEqual(a2['repair_rounds']['mean_round_of_pass'], 1)
        self.assertEqual(a2['tokens_unavailable_calls'], 1)
        self.assertEqual(a2['input_tokens']['total'], 10)
        a1 = m['by_group']['static']['A1']
        self.assertEqual(a1['syntax_validity']['unique_generations'], 1)  # cycle excluded
        self.assertEqual(a1['no_response_rounds'], 1)
        self.assertEqual(a1['repair_rounds']['mean_per_trajectory'], 1)  # only responded repair calls
        self.assertEqual(a1['intent_satisfaction']['environment_error'], 1)
        self.assertEqual(m['by_method']['B1']['repair_rounds']['mean_per_trajectory'], 0)


if __name__ == '__main__':
    unittest.main()
