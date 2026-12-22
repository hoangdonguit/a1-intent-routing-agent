"""Fresh-choice eval_l1 entry point: evaluation split (static/OSPF/path), 14B, hint level L1, 5400 s call deadline.

Extra offline action `freeze-eval` records the evaluator-controls basis (no calibration rerun). Locked files only imported."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import eval_common as ec
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_eval_l1 as prep
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing.ollama_stream import StreamingClient

OUT = ROOT / 'runs/fresh-choice-eval_l1-20261212-01'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'
DEADLINE_SECONDS = 5400


class LongDeadlineClient(StreamingClient):
    def chat_once(self, payload, timeout, raw_path):
        return super().chat_once(payload, max(timeout, DEADLINE_SECONDS), raw_path)


def main():
    ec.install_runner()
    v2.VERSION, v2.BGP_PROMPT = prep.VERSION, prep.BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.StreamingClient = LongDeadlineClient
    runner.prep.MODEL, runner.prep.DIGEST = prep.MODEL, prep.DIGEST
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep.OUT, prep.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep.check(prep_dir)
    runner.next_payload = run4.next_payload
    if len(sys.argv) > 1 and sys.argv[1] == 'freeze-eval':
        out = OUT
        if '--out' in sys.argv:
            out = Path(sys.argv[sys.argv.index('--out') + 1]).resolve()
        ec.freeze_eval(out)
        return
    runner.main()


if __name__ == '__main__':
    main()
