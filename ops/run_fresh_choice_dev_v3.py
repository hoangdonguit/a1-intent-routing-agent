"""Fresh-choice v3 entry point: the v2 runner with the v3 prompt identity.

The v2 runner is locked by closed manifests, so this wrapper only sets the version and
eBGP prompt name it records, inside main() (no import-time side effects). Payloads come
from the sealed v3 preparation (--prep, --arm treatment); all logic is the v2 runner.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import prepare_fresh_choice_dev_v3 as prep3
from a1_intent_routing import fresh_choice_v2 as v2

OUT = ROOT / 'runs/fresh-choice-dev-v3-20261209-02'


def main():
    v2.VERSION, v2.BGP_PROMPT = prep3.VERSION, prep3.BGP_TREATMENT
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep3.OUT, prep3.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep3.check(prep_dir)  # v3 prep seals its own arms
    runner.main()


if __name__ == '__main__':
    main()
