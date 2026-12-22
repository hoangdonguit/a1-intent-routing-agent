"""Bounded guard-feedback continuation: max two new calls, unchanged contract."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import repair_bgp_guard as engine
from a1_intent_routing.bgp_action_guard import feedback
from a1_intent_routing.bgp_actions import apply
from a1_intent_routing.bgp_plan import semantic_digest
from a1_intent_routing.bgp_hybrid_eval import dump
from a1_intent_routing.run_lock import acquire
from finish_bgp_7b_pair import CorrectedGuard

SOURCE = engine.OUT
OUT = ROOT / 'runs/bgp-guard-continuation-20261122-01'


def prepare():
    source = engine.checked()
    result = json.loads((SOURCE / 'summary.json').read_text())
    if result.get('gate') != 'transaction_rejected':
        raise RuntimeError('Only an evidenced rejected transaction can continue')
    files = dict(source['files'])
    files.update({str(p.relative_to(ROOT)): engine.old.pair.sha(p) for p in [
        Path(__file__).resolve(), SOURCE / 'plan.json', SOURCE / 'summary.json',
        SOURCE / 'guard.json', SOURCE / 'actions.json', SOURCE / 'request.json']})
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'plan.json', {'version': 'bgp-public-guard-continuation-v1',
          'max_new_calls': 2, 'primary_updated': False, 'source': str(SOURCE.relative_to(ROOT)),
          'stop': 'guard pass/schema or environment failure/semantic cycle/two calls; no retry',
          'files': files})
    (OUT / 'plan.sha256').write_text(engine.old.pair.sha(OUT / 'plan.json') + '\n')
    initial = apply(source['parent'], json.loads((SOURCE / 'actions.json').read_text()))
    dump(OUT / 'state.json', {'rounds': [], 'seen': [semantic_digest(initial)], 'terminal': None})
    print('Frozen continuation: max two calls, same guard/contract/model/options.')


def run():
    if engine.old.pair.sha(OUT / 'plan.json') != (OUT / 'plan.sha256').read_text().strip():
        raise RuntimeError('Continuation plan drift')
    plan = json.loads((OUT / 'plan.json').read_text())
    for name, expected in plan['files'].items():
        if engine.old.pair.sha(ROOT / name) != expected:
            raise RuntimeError('Frozen source changed: ' + name)
    state = json.loads((OUT / 'state.json').read_text())
    if state.get('inflight'):
        raise RuntimeError('Interrupted call requires audit, no retry')
    if state['terminal']:
        print('Already terminal:', state['terminal'])
        return
    # Preparation itself must not race another process allocating round paths.
    lock = acquire(ROOT)
    lock.close()
    parent_plan = json.loads((SOURCE / 'plan.json').read_text())
    for index in range(len(state['rounds']), plan['max_new_calls']):
        if (OUT / 'STOP').exists():
            return
        previous = SOURCE if not state['rounds'] else Path(state['rounds'][-1]['path'])
        request = json.loads((SOURCE / 'request.json').read_text())
        body = json.loads(request['messages'][1]['content'])
        report = json.loads((previous / 'guard.json').read_text())
        body['rejected_transaction'] = json.loads((previous / 'actions.json').read_text())
        body['public_guard_feedback'] = json.loads(feedback('A2', report))
        request['messages'][1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
        context = CorrectedGuard().measure(request)
        if not context['within_budget']:
            state['terminal'] = 'context_budget'
            dump(OUT / 'state.json', state)
            return
        directory = OUT / ('repair-' + str(index + 1))
        directory.mkdir()
        dump(directory / 'request.json', request)
        dump(directory / 'preflight.json', context)
        child = deepcopy(parent_plan)
        child.update(scope=plan['version'], request_hash=engine.old.pair.sha(directory / 'request.json'))
        child['files'].update(plan['files'])
        dump(directory / 'plan.json', child)
        (directory / 'plan.sha256').write_text(engine.old.pair.sha(directory / 'plan.json') + '\n')
        state['inflight'] = str(directory)
        dump(OUT / 'state.json', state)
        engine.OUT = directory
        # The child acquires the project lock and never retries a marked call.
        engine.run()
        result = json.loads((directory / 'summary.json').read_text())
        row = {'path': str(directory), 'summary': result}
        state['rounds'].append(row)
        state.pop('inflight')
        if result.get('public_guard_status') == 'pass':
            state['terminal'] = 'guard_pass_full_verification_next'
        elif result.get('gate') != 'transaction_rejected':
            state['terminal'] = 'schema_or_environment_stop'
        else:
            candidate = apply(parent_plan['parent'], json.loads((directory / 'actions.json').read_text()))
            identity = semantic_digest(candidate)
            if identity in state['seen']:
                state['terminal'] = 'stagnated'
            state['seen'].append(identity)
        if not state['terminal'] and index + 1 == plan['max_new_calls']:
            state['terminal'] = 'guard_budget_exhausted'
        dump(OUT / 'state.json', state)
        if state['terminal']:
            print('FINISHED', state['terminal'], flush=True)
            return


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'run', 'stop', 'status'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'run':
        run()
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
    else:
        print((OUT / 'state.json').read_text())


if __name__ == '__main__':
    main()
