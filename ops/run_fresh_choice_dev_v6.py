"""Fresh-choice v6 entry point: v4 repair feedback (A2 next-hop findings) with the router_links round-0 input.

Locked v2-v5 files are only imported. main() sets version/prep identity and the v4 next_payload
(no import-time side effects). A1 is untouched (literal FAIL). The path-deviation finding of v5 is not used.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v6 as prep6
from a1_intent_routing import fresh_choice_v2 as v2

OUT = ROOT / 'runs/fresh-choice-dev-v6-20261210-01'


def main():
    v2.VERSION, v2.BGP_PROMPT = prep6.VERSION, prep6.BGP_TREATMENT
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep6.OUT, prep6.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep6.check(prep_dir)
    runner.next_payload = run4.next_payload
    runner.main()


if __name__ == '__main__':
    main()
