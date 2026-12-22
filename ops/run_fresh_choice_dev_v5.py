"""Fresh-choice v5 entry point: v4 wiring plus A2 path-deviation findings for static/path repairs.

Locked v2-v4 files are only imported. main() sets version/prep identity and replaces next_payload
(no import-time side effects). A1 is untouched (literal FAIL).
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
import prepare_fresh_choice_dev_v5 as prep5
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing import path_deviation_feedback as pdf

OUT = ROOT / 'runs/fresh-choice-dev-v5-20261209-01'
MAX_DEVIATIONS = 2  # path-deviation findings per request; total A2 findings stay <= 8


def next_payload(initial, trial, public, topology, base):
    payload, binding, parent, frame = run4.next_payload(initial, trial, public, topology, base)
    if trial['method'] == 'A2' and public['task_group'] in ('static', 'path_regression') and trial['records']:
        result = json.loads((Path(trial['records'][-1]['directory']) / 'result.json').read_text())
        extra = pdf.findings(result, topology)[:MAX_DEVIATIONS]
        if extra:
            body = json.loads(payload['messages'][-1]['content'])
            body['errors'] = (extra + body['errors'])[:8]
            payload['messages'][-1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    return payload, binding, parent, frame


def main():
    v2.VERSION, v2.BGP_PROMPT = prep5.VERSION, prep5.BGP_TREATMENT
    runner.OUT = OUT
    runner.prep.OUT, runner.prep.GROUPS = prep5.OUT, prep5.CHANGED_GROUPS
    runner.prep.check = lambda prep_dir: prep5.check(prep_dir)
    runner.next_payload = next_payload
    runner.main()


if __name__ == '__main__':
    main()
