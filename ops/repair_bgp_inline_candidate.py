"""Bounded repair from a complete raw-model candidate with qualified peer facts."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_inline as inline
from a1_intent_routing.bgp_inline_policy import resolved_view, schema, VERSION
from a1_intent_routing.bgp_inline_policy_v2 import apply, COMPILER_VERSION
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.bgp_plan import unique_json, semantic_digest
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from finish_bgp_7b_pair import CorrectedGuard


def prepare(source, out):
    old = json.loads((source / 'plan.json').read_text())
    for name, h in old['files'].items():
        if inline.engine.old.pair.sha(ROOT / name) != h:
            raise RuntimeError('Source drift: ' + name)
    raw = json.loads((source / 'raw-response.json').read_text())
    actions = json.loads((source / 'actions.json').read_text())
    if unique_json(raw['message']['content']) != actions:
        raise RuntimeError('Actions differ from real raw output')
    parent = apply(old['parent'], actions)
    saved = source / 'staged-ir.json'
    if not saved.exists():
        saved = source / 'ir.json'
    if parent != json.loads(saved.read_text()):
        raise RuntimeError('Use whole literal failed candidate, not selected-field merge')
    public, topology, base, directory = load_case(ROOT, old['case_id'])
    report = audit(parent, public, topology, profile=PROFILE)
    if report != json.loads((source / 'guard.json').read_text()) or report['status'] != 'fail':
        raise RuntimeError('Current failed guard report required')
    observations = []
    for error in report['errors']:
        if not error['property'].startswith('required_peer:'):
            continue
        expected = error['expected']
        device = next(d for d in parent['devices'] if d['id'] == error['device'])
        rows = [{k: p[k] for k in ('id', 'address', 'remote_as', 'ipv4')}
                for p in device['peers'] if p['remote_as'] == expected['remote_as']]
        observations.append({'device': device['id'], 'expected_public_direct_peer': expected,
                             'candidate_peers_with_same_remote_as': rows,
                             'source': 'public topology plus candidate declarations; not observed sessions'})
    request = json.loads((source / 'request.json').read_text())
    request['messages'][1]['content'] = json.dumps({
        'public': public, 'topology': json.loads((directory / public['topology']).read_text()), 'base': base,
        'source_view': resolved_view(parent, PROFILE),
        'source_status': 'entire failed raw-model candidate, not accepted or deployed',
        'public_guard_feedback': {'status': 'fail', 'errors': report['errors'], 'peer_observations': observations},
        'native_verification': 'not run on this current candidate'}, ensure_ascii=False, separators=(',', ':'))
    request['format'] = schema(base)
    measured = CorrectedGuard().measure(request)
    if not measured['within_budget']:
        raise RuntimeError('Unchanged context does not fit')
    paths = [Path(__file__).resolve()] + [p for p in source.rglob('*') if p.is_file() and p.name != 'terminal.log']
    files = dict(old['files'])
    files.update({str(p.relative_to(ROOT)): inline.engine.old.pair.sha(p) for p in paths})
    out.mkdir(parents=True, exist_ok=False)
    dump(out / 'request.json', request)
    dump(out / 'preflight.json', measured)
    plan = dict(old, version='bgp-inline-qualified-peer-repair-v1', parent=parent,
        parent_hash=semantic_digest(parent), max_calls=1, planned_new_model_calls=1,
        request_hash=inline.engine.old.pair.sha(out / 'request.json'), files=files,
        scope='one saved failed-candidate A2 repair, no new comparative benchmark')
    dump(out / 'plan.json', plan)
    (out / 'plan.sha256').write_text(inline.engine.old.pair.sha(out / 'plan.json') + '\n')
    print('One qualified-peer repair prepared;', measured['prompt_tokens'], 'input tokens.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    parser.add_argument('--source', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.action == 'prepare':
        if args.source is None:
            parser.error('--source is required for preparation')
        prepare(args.source.resolve(), out)
    else:
        inline.OUT = out
        inline.apply = apply
        inline.engine.OUT = out
        inline.engine.checked()
        if args.action == 'check':
            print('Qualified-peer source hashes verified.')
        else:
            inline.engine.stage = inline.stage
            try:
                inline.engine.run()
            finally:
                path = out / 'summary.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    result.update(wire_contract=VERSION, compiler_version=COMPILER_VERSION,
                                  raw_wire_schema_valid=(out / 'raw-wire-schema.json').exists())
                    dump(path, result)


if __name__ == '__main__':
    main()
