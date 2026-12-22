"""Fresh-choice v9 entry point: 14B on all eight dev cases, v4 A2 feedback, eBGP atomic repair prompt replaced at runtime.

Locked files are only imported; main() sets model/digest, the controller repair prompt and the v4 next_payload (no import-time side effects).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v9 as prep9
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2

OUT = ROOT / 'runs/fresh-choice-dev-v9-20261211-01'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'


def main():
    v2.VERSION, v2.BGP_PROMPT = prep9.VERSION, prep9.BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.prep.MODEL, runner.prep.DIGEST = prep9.MODEL, prep9.DIGEST
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep9.OUT, prep9.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep9.check(prep_dir)
    runner.next_payload = run4.next_payload
    runner.main()


if __name__ == '__main__':
    main()
