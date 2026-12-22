"""Fresh-choice v10 entry point: eBGP dev cases only, 14B, prompt bgp-fresh-host-source-v5, 5400 s call deadline.

Locked files are only imported. main() sets model/digest, version, the eBGP prompt, restricts selection to ebgp_prefix
(calibration still covers all eight), then runs the v9 wiring (v4 A2 feedback, atomic repair prompt v2).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v10 as prep10
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing.ollama_stream import StreamingClient

OUT = ROOT / 'runs/fresh-choice-dev-v10-20261211-01'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'
DEADLINE_SECONDS = 5400


class LongDeadlineClient(StreamingClient):
    def chat_once(self, payload, timeout, raw_path):
        return super().chat_once(payload, max(timeout, DEADLINE_SECONDS), raw_path)


def main():
    original = runner.selected
    v2.VERSION, v2.BGP_PROMPT = prep10.VERSION, prep10.BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.StreamingClient = LongDeadlineClient
    runner.prep.MODEL, runner.prep.DIGEST = prep10.MODEL, prep10.DIGEST
    runner.selected = lambda groups=None: [e for e in original(groups) if e['task_group'] == prep10.GROUP]
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep10.OUT, prep10.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep10.check(prep_dir)
    runner.next_payload = run4.next_payload
    runner.main()


if __name__ == '__main__':
    main()
