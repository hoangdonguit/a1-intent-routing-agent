"""One coverage-adaptation call after full native lab pass. No grader changes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_inline as inline
from a1_intent_routing.bgp_origin_adaptation import apply, OriginScopeError, VERSION as ADAPT_VERSION
from a1_intent_routing.bgp_coverage_advisory import build, nonorigin_signature
from a1_intent_routing.bgp_rule_edit import schema, VERSION
from a1_intent_routing.bgp_inline_fields import resolved_view
from a1_intent_routing.bgp_inline_compiler_v3 import render, COMPILER_VERSION
from a1_intent_routing.bgp_public_precheck_v3 import audit, PROFILE
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.bgp_plan import unique_json, semantic_digest
from a1_intent_routing.bgp_rule_edit import apply as parent_apply
from finish_bgp_7b_pair import CorrectedGuard

SOURCE = ROOT / 'runs/bgp-rule-repair-20261124-01'
LAB = ROOT / 'runs/bgp-rule-full-lab-20261124-01'
OUT = ROOT / 'runs/bgp-origin-adaptation-20261124-01'


def prepare():
    old = json.loads((SOURCE / 'plan.json').read_text())
    for name, h in old['files'].items():
        if inline.engine.old.pair.sha(ROOT / name) != h:
            raise RuntimeError('Source drift: ' + name)
    state = json.loads((LAB / 'state.json').read_text())
    if state.get('inflight') or state.get('restore', {}).get('status') != 'pass':
        raise RuntimeError('Require completed, restored lab')
    result_path = Path(state['completed']['A2']['result'])
    result = json.loads(result_path.read_text())
    parent = json.loads((SOURCE / 'ir.json').read_text())
    raw = json.loads((SOURCE / 'raw-response.json').read_text())
    if parent_apply(old['parent'], unique_json(raw['message']['content'])) != parent:
        raise RuntimeError('Native-tested parent differs from raw model decisions')
    public, topology, base, directory = load_case(ROOT, old['case_id'])
    advisory = json.loads(build(parent, topology, result))
    advisory.pop('instruction')
    advisory['functional_checks'] = 'syntax/scope/native lab pass; no-export assertions not applicable for BGP01; original aggregate E/disagreements retained'
    request = json.loads((SOURCE / 'request.json').read_text())
    request['format'] = schema(base)
    request['messages'] = [
        {'role': 'system', 'content': (ROOT / 'prompts/bgp-origin-adaptation-v1.txt').read_text()},
        {'role': 'user', 'content': json.dumps({'public': public,
         'topology': json.loads((directory / public['topology']).read_text()), 'base': base,
         'source_view': resolved_view(parent, PROFILE), 'coverage_advisory': advisory,
         'retained_disagreement_ids': [d['property_id'] for d in result.get('disagreements', [])]},
         ensure_ascii=False, separators=(',', ':'))}]
    context = CorrectedGuard().measure(request)
    if not context['within_budget']:
        raise RuntimeError('Unchanged context/output reserve exceeded')
    sources = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_origin_adaptation.py',
               ROOT / 'prompts/bgp-origin-adaptation-v1.txt', SOURCE / 'plan.json', SOURCE / 'request.json',
               SOURCE / 'ir.json', SOURCE / 'raw-response.json', LAB / 'plan.json', LAB / 'state.json']
    sources += [p for p in result_path.parent.rglob('*') if p.is_file()]
    files = dict(old['files'])
    files.update({str(p.relative_to(ROOT)): inline.engine.old.pair.sha(p) for p in sources})
    OUT.mkdir(exist_ok=False)
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', context)
    dump(OUT / 'advisory.json', advisory)
    plan = dict(old, version=ADAPT_VERSION, parent=parent, parent_hash=semantic_digest(parent),
                max_calls=1, planned_new_model_calls=1, parent_lab_result=str(result_path),
                scope='one native-pass coverage-only adaptation diagnostic; not a standard A2 trajectory',
                request_hash=inline.engine.old.pair.sha(OUT / 'request.json'), files=files)
    dump(OUT / 'plan.json', plan)
    (OUT / 'plan.sha256').write_text(inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('Origin-only adaptation prepared;', context['prompt_tokens'], 'input tokens; one call.')


def scoped_apply(source, wire):
    try:
        candidate = apply(source, wire)
    except OriginScopeError as exc:
        dump(OUT / 'origin-scope.json', {'status': 'fail', 'error': str(exc)})
        raise
    dump(OUT / 'origin-scope.json', {'status': 'pass', 'source_nonorigin_hash': nonorigin_signature(source),
                                    'candidate_nonorigin_hash': nonorigin_signature(candidate)})
    return candidate


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        inline.OUT = OUT
        inline.apply = scoped_apply
        inline.schema = schema
        inline.audit = audit
        inline.engine.OUT = OUT
        inline.engine.render = render
        inline.engine.checked()
        if args.action == 'check':
            print('Native-pass eligibility, scope/model/source hashes verified.')
        else:
            inline.engine.stage = inline.stage
            try:
                inline.engine.run()
            finally:
                path = OUT / 'summary.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    result.update(wire_contract=VERSION, compiler_version=COMPILER_VERSION,
                                  raw_wire_schema_valid=(OUT / 'raw-wire-schema.json').exists())
                    scope = OUT / 'origin-scope.json'
                    result['origin_scope_status'] = json.loads(scope.read_text())['status'] if scope.exists() else 'not_run'
                    if result['origin_scope_status'] == 'fail':
                        result['gate'] = 'adaptation_scope'
                    dump(path, result)


if __name__ == '__main__':
    main()
