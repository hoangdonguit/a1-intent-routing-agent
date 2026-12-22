"""Fresh-choice v8 entry point: v6 wiring with Qwen2.5-14B on dev_path_regression_01 only.

Locked files are only imported. main() sets model/digest on the v2 prep module, restricts case selection to the single
probe case (calibration still covers all eight) and uses the v4 A2 feedback as in v6. No import-time side effects.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v8 as prep8
from a1_intent_routing import fresh_choice_v2 as v2

OUT = ROOT / 'runs/fresh-choice-dev-v8-20261210-01'


def main():
    original = runner.selected
    v2.VERSION, v2.BGP_PROMPT = prep8.VERSION, prep8.BGP_TREATMENT
    runner.prep.MODEL, runner.prep.DIGEST = prep8.MODEL, prep8.DIGEST
    runner.selected = lambda groups=None: [e for e in original(groups) if e['case_id'] == prep8.CASE]
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep8.OUT, prep8.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep8.check(prep_dir)
    runner.next_payload = run4.next_payload
    runner.main()


if __name__ == '__main__':
    main()
