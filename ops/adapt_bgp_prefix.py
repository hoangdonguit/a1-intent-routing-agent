"""One prefix-granularity coverage diagnostic; do not reopen the no-op run."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import adapt_bgp_origin as engine
from a1_intent_routing.bgp_prefix_edit import apply, schema, VERSION
from a1_intent_routing.bgp_coverage_advisory import nonorigin_signature
from a1_intent_routing.bgp_plan import PlanError
from a1_intent_routing.bgp_hybrid_eval import dump
from finish_bgp_7b_pair import CorrectedGuard

OLD = engine.OUT
OUT = ROOT / 'runs/bgp-prefix-adaptation-20261124-01'


def scoped(source, wire):
    candidate = apply(source, wire)
    if any(a['op'] not in ('set_originate', 'remove_origin_prefix', 'add_origin_prefix') for a in wire['actions']):
        raise PlanError('Coverage stage accepts only originate edits')
    if nonorigin_signature(source) != nonorigin_signature(candidate):
        raise PlanError('Protected decisions changed')
    dump(OUT / 'origin-scope.json', {'status': 'pass', 'source_nonorigin_hash': nonorigin_signature(source),
                                   'candidate_nonorigin_hash': nonorigin_signature(candidate)})
    return candidate


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        engine.inline.engine.OUT = OLD
        old = engine.inline.engine.checked()
        summary = json.loads((OLD / 'summary.json').read_text())
        if summary['network_decisions_changed']:
            raise RuntimeError('This diagnostic retains the original no-op outcome')
        request = json.loads((OLD / 'request.json').read_text())
        request['format'] = schema({d['id'] for d in old['parent']['devices']})
        request['messages'][0]['content'] = request['messages'][0]['content'].replace(
            'bgp-inline-policy-actions-v3', VERSION).replace('Only set_originate operations are accepted',
            'Only set_originate, remove_origin_prefix and add_origin_prefix operations are accepted')
        request['messages'][0]['content'] += ('\nremove_origin_prefix removes exactly the prefix you name from the device you name. '
            'add_origin_prefix adds exactly your chosen prefix. Neither operation infers values. '
            'All other operation types remain in the schema but are out of scope for this coverage-only diagnostic.')
        context = CorrectedGuard().measure(request)
        if not context['within_budget']:
            raise RuntimeError('Context exceeded')
        OUT.mkdir()
        dump(OUT / 'request.json', request)
        dump(OUT / 'preflight.json', context)
        files = dict(old['files'])
        paths = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_prefix_edit.py',
                 OLD / 'plan.json', OLD / 'summary.json', OLD / 'request.json']
        files.update({str(p.relative_to(ROOT)): engine.inline.engine.old.pair.sha(p) for p in paths})
        old.update(version='bgp-prefix-coverage-diagnostic-v1', wire_contract=VERSION,
                   max_calls=1, planned_new_model_calls=1, files=files,
                   request_hash=engine.inline.engine.old.pair.sha(OUT / 'request.json'))
        dump(OUT / 'plan.json', old)
        (OUT / 'plan.sha256').write_text(engine.inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
        print('Prefix-level diagnostic prepared; max one 7B call.')
    else:
        engine.OUT = OUT
        engine.inline.engine.OUT = OUT
        engine.inline.engine.checked()
        if args.action == 'check':
            print('Prefix diagnostic hashes verified.')
        else:
            engine.inline.OUT = OUT
            engine.inline.apply = scoped
            engine.inline.schema = schema
            engine.inline.audit = engine.audit
            engine.inline.engine.render = engine.render
            engine.inline.engine.stage = engine.inline.stage
            try:
                engine.inline.engine.run()
            finally:
                p = OUT / 'summary.json'
                if p.exists():
                    result = json.loads(p.read_text())
                    result.update(wire_contract=VERSION, raw_wire_schema_valid=(OUT / 'raw-wire-schema.json').exists())
                    result['origin_scope_status'] = 'pass' if (OUT / 'origin-scope.json').exists() else 'not_passed'
                    dump(p, result)


if __name__ == '__main__':
    main()
