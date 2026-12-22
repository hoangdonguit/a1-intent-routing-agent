from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts')]
import analyze_fresh_choice as an


class AnalyzeTest(unittest.TestCase):
    def test_sign_test(self):
        self.assertEqual(an.sign_p(0, 0), 1.0)
        self.assertAlmostEqual(an.sign_p(5, 0), 2 / 32)
        self.assertEqual(an.sign_p(3, 3), 1.0)

    def test_run_v13b_path_group(self):
        run = ROOT / 'runs/fresh-choice-dev-v13b-20261212-01'
        if not run.exists():
            self.skipTest('run absent')
        g = an.analyze(run)['path_regression']
        self.assertEqual(g['cases'], 2)
        self.assertAlmostEqual(g['pass_rate']['B1'], 0.5)
        self.assertAlmostEqual(g['pass_rate']['A2'], 1.0)
        self.assertEqual(g['pairs']['A2-B1']['better'], 1)


if __name__ == '__main__':
    unittest.main()
