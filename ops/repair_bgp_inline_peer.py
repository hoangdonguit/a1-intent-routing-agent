"""One repair from the entire failed model candidate, never a merged solution."""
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
from a1_intent_routing.bgp_plan import semantic_digest
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from finish_bgp_7b_pair import CorrectedGuard

SOURCE = ROOT / 'runs/bgp-inline-rematerialized-20261122-01'
OUT = ROOT / 'runs/bgp-inline-peer-repair-20261122-01'


def prepare():
    old = json.loads((SOURCE / 'plan.json').read_text())
    for name, h in old['files'].items():
        if inline.engine.old.pair.sha(ROOT / name) != h:
            raise RuntimeError('Source drift: ' + name)
    parent = json.loads((SOURCE / 'ir.json').read_text())
    public, topology, base, _ = load_case(ROOT, old['case_id'])
    report = audit(parent, public, topology, profile=PROFILE)
    if report != json.loads((SOURCE / 'guard.json').read_text()) or report['status'] != 'fail':
        raise RuntimeError('Full failed parent/report not verified')
    request = json.loads((inline.OUT / 'request.json').read_text())
    original = json.loads(request['messages'][1]['content'])
    request['messages'][1]['content'] = json.dumps({
        'public': public, 'topology': original['topology'], 'base': base,
        'source_view': resolved_view(parent, PROFILE),
        'source_status': 'entire materialized failed model candidate; not accepted or deployed; no selected-field merge',
        'public_guard_feedback': {'status': 'fail', 'errors': report['errors']},
        'native_verification': 'not run on this candidate; no old native observations asserted as current'},
        ensure_ascii=False, separators=(',', ':'))
    request['format'] = schema(base)
    measured = CorrectedGuard().measure(request)
    if not measured['within_budget']:
        raise RuntimeError('Peer repair does not fit unchanged context')
    paths = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_inline_policy_v2.py',
             ROOT / 'ops/probe_bgp_inline.py', inline.OUT / 'request.json']
    paths += [p for p in SOURCE.rglob('*') if p.is_file()]
    files = dict(old['files'])
    files.update({str(p.relative_to(ROOT)): inline.engine.old.pair.sha(p) for p in paths})
    OUT.mkdir()
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', measured)
    dump(OUT / 'plan.json', dict(old, version='bgp-inline-failed-parent-repair-v1',
        output_contract='bgp-inline-materialized-v2', wire_contract=VERSION,
        compiler_version=COMPILER_VERSION, parent=parent, parent_hash=semantic_digest(parent),
        source_parent_status='failed full model candidate, not deployed', max_calls=1,
        scope='one dev repair from whole failed candidate; not a frozen comparative trajectory',
        request_hash=inline.engine.old.pair.sha(OUT / 'request.json'), files=files))
    (OUT / 'plan.sha256').write_text(inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('One full-failed-parent repair prepared;', measured['prompt_tokens'], 'input tokens.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        inline.OUT = OUT
        inline.apply = apply
        inline.engine.OUT = OUT
        inline.engine.checked()
        if args.action == 'check':
            print('Failed-parent source/compiler hashes verified.')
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
