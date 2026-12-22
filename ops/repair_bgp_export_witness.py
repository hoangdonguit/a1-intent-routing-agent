"""One A2 call with qualified export bindings, unchanged action contract/grader."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import repair_bgp_guard as engine
from a1_intent_routing.bgp_actions import apply
from a1_intent_routing.bgp_export_witness import feedback, VERSION
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from finish_bgp_7b_pair import CorrectedGuard

SOURCE = engine.OUT
CONT = ROOT / 'runs/bgp-guard-continuation-20261122-01'
OUT = ROOT / 'runs/bgp-export-witness-20261122-01'


def prepare():
    plan = engine.checked()
    state = json.loads((CONT / 'state.json').read_text())
    if state['terminal'] != 'stagnated' or not state['rounds']:
        raise RuntimeError('Require the closed stagnation diagnostic')
    previous = Path(state['rounds'][-1]['path'])
    report = json.loads((previous / 'guard.json').read_text())
    rejected = json.loads((previous / 'actions.json').read_text())
    staged = apply(plan['parent'], rejected)
    public, topology, _, _ = load_case(ROOT, plan['case_id'])
    request = json.loads((SOURCE / 'request.json').read_text())
    body = json.loads(request['messages'][1]['content'])
    body['rejected_transaction'] = rejected
    body['public_guard_feedback'] = json.loads(feedback('A2', report, staged, public, topology))
    request['messages'][1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    measured = CorrectedGuard().measure(request)
    if not measured['within_budget']:
        raise RuntimeError('Qualified feedback exceeds unchanged context')
    sources = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_export_witness.py',
               SOURCE / 'plan.json', SOURCE / 'request.json', CONT / 'state.json',
               previous / 'guard.json', previous / 'actions.json', previous / 'summary.json']
    child = dict(plan)
    child['files'] = dict(plan['files'])
    child['files'].update({str(p.relative_to(ROOT)): engine.old.pair.sha(p) for p in sources})
    child.update(version=VERSION, scope='one saved-parent export-witness diagnostic; no model comparison',
                 max_calls=1, timeout_seconds=900)
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', measured)
    child['request_hash'] = engine.old.pair.sha(OUT / 'request.json')
    dump(OUT / 'plan.json', child)
    (OUT / 'plan.sha256').write_text(engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('One witness-feedback call prepared;', measured['prompt_tokens'], 'input tokens.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        engine.OUT = OUT
        engine.checked()
        if args.action == 'check':
            print('Witness feedback and source hashes verified.')
        else:
            engine.run()


if __name__ == '__main__':
    main()
