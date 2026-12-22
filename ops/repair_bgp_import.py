"""One native-backed A2 import repair; preserve the complete lab-tested parent."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_inline as inline
from a1_intent_routing.bgp_inline_compiler_v3 import render, COMPILER_VERSION
from a1_intent_routing.bgp_inline_fields import apply, schema, resolved_view, VERSION
from a1_intent_routing.bgp_import_witness import build
from a1_intent_routing.bgp_public_precheck_v3 import audit
from a1_intent_routing.bgp_plan import unique_json, semantic_digest
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from finish_bgp_7b_pair import CorrectedGuard

SOURCE = ROOT / 'runs/bgp-inline-address-field-repair-20261122-01'
LAB = ROOT / 'runs/bgp-inline-full-lab-20261122-01'
OUT = ROOT / 'runs/bgp-native-import-repair-20261122-01'


def prepare():
    previous = json.loads((SOURCE / 'plan.json').read_text())
    for name, h in previous['files'].items():
        if inline.engine.old.pair.sha(ROOT / name) != h:
            raise RuntimeError('Saved source drift: ' + name)
    state = json.loads((LAB / 'state.json').read_text())
    if state.get('inflight') or state.get('restore', {}).get('status') != 'pass':
        raise RuntimeError('Prior lab must be restored and idle')
    result_path = Path(state['completed']['A2']['result'])
    result = json.loads(result_path.read_text())
    parent = json.loads((SOURCE / 'ir.json').read_text())
    raw = json.loads((SOURCE / 'raw-response.json').read_text())
    actions = unique_json(raw['message']['content'])
    if apply(previous['parent'], actions) != parent:
        raise RuntimeError('Entire literal model parent must match')
    public, topology, base, directory = load_case(ROOT, previous['case_id'])
    feedback = build(parent, topology, public, result)
    request = json.loads((SOURCE / 'request.json').read_text())
    request['messages'][1]['content'] = json.dumps({
        'public': public, 'topology': json.loads((directory / public['topology']).read_text()),
        'base': base, 'source_view': resolved_view(parent, 'frr-10.7.1-traditional-requires-policy-v1'),
        'source_status': 'whole lab-tested failed model candidate; all disagreement/coverage retained',
        'native_failure_feedback': feedback}, ensure_ascii=False, separators=(',', ':'))
    request['format'] = schema(base)
    context = CorrectedGuard().measure(request)
    if not context['within_budget']:
        raise RuntimeError('Unchanged context/output budget exceeded')
    paths = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_import_witness.py',
             SOURCE / 'plan.json', SOURCE / 'request.json', SOURCE / 'ir.json',
             SOURCE / 'raw-response.json', LAB / 'plan.json', LAB / 'state.json']
    paths += [p for p in result_path.parent.rglob('*') if p.is_file()]
    files = dict(previous['files'])
    files.update({str(p.relative_to(ROOT)): inline.engine.old.pair.sha(p) for p in paths})
    OUT.mkdir(exist_ok=False)
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', context)
    dump(OUT / 'feedback.json', feedback)
    plan = dict(previous, version='bgp-native-import-repair-v1', parent=parent,
                parent_hash=semantic_digest(parent), max_calls=1, planned_new_model_calls=1,
                scope='one dev A2 repair from corroborated native prefix failure; not a pre-frozen comparative trajectory',
                parent_lab_result=str(result_path),
                request_hash=inline.engine.old.pair.sha(OUT / 'request.json'), files=files)
    dump(OUT / 'plan.json', plan)
    (OUT / 'plan.sha256').write_text(inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('Prepared one native-import repair;', context['prompt_tokens'], 'input tokens; no generation.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        inline.OUT = OUT
        inline.apply = apply
        inline.schema = schema
        inline.audit = audit
        inline.engine.OUT = OUT
        inline.engine.render = render
        inline.engine.checked()
        if args.action == 'check':
            print('Native import witnesses/source hashes verified.')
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
                    dump(path, result)


if __name__ == '__main__':
    main()
