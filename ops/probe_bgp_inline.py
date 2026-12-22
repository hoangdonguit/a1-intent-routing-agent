"""One pre-calibrated peer-local permit/deny diagnostic; no automatic retry."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import repair_bgp_guard as engine
from a1_intent_routing.bgp_inline_policy import schema, apply, resolved_view, VERSION
from a1_intent_routing.bgp_actions import apply as old_apply
from a1_intent_routing.bgp_plan import PlanError
from a1_intent_routing.bgp_action_guard import RejectedTransaction, UnsupportedGuard
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from finish_bgp_7b_pair import CorrectedGuard

OUT = ROOT / 'runs/bgp-inline-policy-20261122-01'
SOURCE = ROOT / 'runs/bgp-export-witness-20261122-01'
CONTROL = ROOT / 'runs/bgp-inline-controls-20261122-01'


def prepare():
    calibration = json.loads((CONTROL / 'summary.json').read_text())
    if len(calibration['controls']) != 10 or not all(c['byte_exact'] for c in calibration['controls']):
        raise RuntimeError('Control roundtrip failed')
    if calibration['explicit_deny_syntax'] != 'pass' or calibration['explicit_deny_batfish'] != 'fail':
        raise RuntimeError('Deny semantics not calibrated')
    source = json.loads((SOURCE / 'plan.json').read_text())
    for name, h in source['files'].items():
        if engine.old.pair.sha(ROOT / name) != h:
            raise RuntimeError('Saved source drift: ' + name)
    public, topology, base, directory = load_case(ROOT, source['case_id'])
    previous = json.loads((SOURCE / 'request.json').read_text())
    original_body = json.loads(previous['messages'][1]['content'])
    old_wire = json.loads((SOURCE / 'actions.json').read_text())
    rejected = old_apply(source['parent'], old_wire)
    report = json.loads((SOURCE / 'guard.json').read_text())
    if audit(rejected, public, topology, profile=PROFILE) != report:
        raise RuntimeError('Rejected report does not reproduce')
    body = {'public': public, 'topology': json.loads((directory / public['topology']).read_text()),
            'base': base, 'source_view': resolved_view(source['parent'], PROFILE),
            'rejected_view': resolved_view(rejected, PROFILE),
            'public_guard_feedback': {'status': 'transaction_rejected', 'errors': report['errors']},
            'observed_native_feedback': original_body['observed_native_feedback'],
            'view_semantics': 'Resolved source/rejected policies only. Unattached means default deny in the calibrated traditional profile. No source decisions are changed until explicit model actions.'}
    request = {k: v for k, v in previous.items() if k not in ('messages', 'format')}
    request.update(format=schema(base), messages=[
        {'role': 'system', 'content': (ROOT / 'prompts/bgp-inline-policy-v1.txt').read_text()},
        {'role': 'user', 'content': json.dumps(body, ensure_ascii=False, separators=(',', ':'))}])
    context = CorrectedGuard().measure(request)
    if not context['within_budget']:
        raise RuntimeError('Resolved views exceed unchanged context/output budget')
    paths = [Path(__file__).resolve(), ROOT / 'prompts/bgp-inline-policy-v1.txt',
             ROOT / 'src/a1_intent_routing/bgp_inline_policy.py',
             ROOT / 'ops/replay_bgp_actions.py', SOURCE / 'plan.json', SOURCE / 'summary.json',
             SOURCE / 'request.json', SOURCE / 'actions.json', SOURCE / 'guard.json']
    paths += [p for p in CONTROL.rglob('*') if p.is_file()]
    files = dict(source['files'])
    files.update({str(p.relative_to(ROOT)): engine.old.pair.sha(p) for p in paths})
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', context)
    dump(OUT / 'plan.json', dict(source, version=VERSION, output_contract=VERSION,
          scope='one saved-parent 7B inline-policy diagnostic; input/output representation changed, not a controlled model comparison',
          max_calls=1, timeout_seconds=900, request_hash=engine.old.pair.sha(OUT / 'request.json'), files=files))
    (OUT / 'plan.sha256').write_text(engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('One inline-policy diagnostic prepared:', context['prompt_tokens'], 'input tokens, zero generation.')


def stage(source, wire, public, topology):
    from jsonschema import Draft202012Validator
    errors = list(Draft202012Validator(schema({d['id'] for d in source['devices']})).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    dump(OUT / 'raw-wire-schema.json', {'status': 'pass'})
    try:
        candidate = apply(source, wire)
    except PlanError as exc:
        dump(OUT / 'materialization.json', {'status': 'fail', 'error': str(exc)})
        raise
    dump(OUT / 'materialization.json', {'status': 'pass'})
    dump(OUT / 'staged-ir.json', candidate)
    report = audit(candidate, public, topology, profile=PROFILE)
    if report['status'] == 'environment_error':
        raise UnsupportedGuard('Uncalibrated public guard coverage')
    if report['status'] != 'pass':
        raise RejectedTransaction(report)
    return candidate, report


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
            print('Inline compiler/control/source hashes verified.')
        else:
            engine.stage = stage
            try:
                engine.run()
            finally:
                path = OUT / 'summary.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    result['output_contract'] = VERSION
                    result['raw_wire_schema_valid'] = (OUT / 'raw-wire-schema.json').exists()
                    materialized = OUT / 'materialization.json'
                    result['ir_materialization_status'] = json.loads(materialized.read_text())['status'] if materialized.exists() else 'not_run'
                    dump(path, result)


if __name__ == '__main__':
    main()
