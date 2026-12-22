"""Fresh-choice v7 entry point: v6 wiring plus a runtime-replaced eBGP atomic repair prompt.

Locked files are only imported; fresh_choice_controller.ATOMIC_PROMPT is replaced in main() (no import-time side effects).
A1 still receives FAIL, A2 the v4 feedback; both get the same repair prompt.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v7 as prep7
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2

OUT = ROOT / 'runs/fresh-choice-dev-v7-20261210-01'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'


def main():
    v2.VERSION, v2.BGP_PROMPT = prep7.VERSION, prep7.BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep7.OUT, prep7.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep7.check(prep_dir)
    runner.next_payload = run4.next_payload
    runner.main()


if __name__ == '__main__':
    main()
