"""Fresh-choice v12 entry point: eBGP dev, 14B, hint level L0, A2 + peer_link_check, 5400 s call deadline.

Locked files are only imported. main() sets model/digest, version, the eBGP prompt, restricts selection to ebgp_prefix
(calibration still covers all eight), then runs the v9 wiring (v4 A2 feedback, atomic repair prompt v2).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import json
import run_fresh_choice_dev_v4 as run4
from a1_intent_routing import bgp_peer_feedback as pf
import prepare_fresh_choice_dev_v12 as prep12
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing.ollama_stream import StreamingClient

OUT = ROOT / 'runs/fresh-choice-dev-v12-20261211-01'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'
DEADLINE_SECONDS = 5400


class LongDeadlineClient(StreamingClient):
    def chat_once(self, payload, timeout, raw_path):
        return super().chat_once(payload, max(timeout, DEADLINE_SECONDS), raw_path)


MAX_EXTRA = 3  # peer findings per request; total A2 findings stay <= 8


def next_payload(initial, trial, public, topology, base):
    payload, binding, parent, frame = run4.next_payload(initial, trial, public, topology, base)
    if trial['method'] == 'A2' and public['task_group'] == 'ebgp_prefix' and trial['records']:
        folder = Path(trial['records'][-1]['directory']) / 'configs'
        configs = {p.stem: p.read_text() for p in folder.glob('*.conf')}
        extra = pf.findings(configs, topology, public['specification']['bgp']['asns'])[:MAX_EXTRA]
        if extra:
            body = json.loads(payload['messages'][-1]['content'])
            body['findings'] = (extra + body['findings'])[:8]
            payload['messages'][-1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    return payload, binding, parent, frame


def main():
    original = runner.selected
    v2.VERSION, v2.BGP_PROMPT = prep12.VERSION, prep12.BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.StreamingClient = LongDeadlineClient
    runner.prep.MODEL, runner.prep.DIGEST = prep12.MODEL, prep12.DIGEST
    runner.selected = lambda groups=None: [e for e in original(groups) if e['task_group'] in prep12.GROUPS]
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep12.OUT, prep12.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep12.check(prep_dir)
    runner.next_payload = next_payload
    runner.main()


if __name__ == '__main__':
    main()
