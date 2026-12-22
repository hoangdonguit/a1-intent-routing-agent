"""Fresh-choice v4 entry point: the v2 runner plus A2 next-hop findings for static/path repairs.

Locked v2/v3 files are only imported. main() sets the recorded version and replaces
next_payload with a wrapper (no import-time side effects). A1 is untouched (literal FAIL).
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import prepare_fresh_choice_dev_v4 as prep4
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing import static_next_hop_feedback as nh

OUT = ROOT / 'runs/fresh-choice-dev-v4-20261209-01'
MAX_EXTRA = 3  # next-hop findings per request; total A2 findings stay <= 8
_original = runner.next_payload


def next_payload(initial, trial, public, topology, base):
    payload, binding, parent, frame = _original(initial, trial, public, topology, base)
    if trial['method'] == 'A2' and public['task_group'] in ('static', 'path_regression') and trial['records']:
        configs = {p.stem: p.read_text() for p in (Path(trial['records'][-1]['directory']) / 'configs').glob('*.conf')}
        extra = nh.findings(configs, topology)[:MAX_EXTRA]
        if extra:
            body = json.loads(payload['messages'][-1]['content'])
            body['errors'] = (extra + body['errors'])[:8]
            payload['messages'][-1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    return payload, binding, parent, frame


def main():
    v2.VERSION, v2.BGP_PROMPT = prep4.VERSION, prep4.BGP_TREATMENT
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep4.OUT, prep4.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep4.check(prep_dir)  # v4 prep seals its own arms
    runner.next_payload = next_payload
    runner.main()


if __name__ == '__main__':
    main()
