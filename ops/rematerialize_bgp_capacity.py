"""Versioned re-evaluation of one saved output; no generation or lab changes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_inline_compiler_v3 import apply, render, COMPILER_VERSION
from a1_intent_routing.bgp_public_precheck_v3 import audit, PROFILE
from a1_intent_routing.bgp_plan import unique_json, semantic_digest
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire
from compare_bgp_7b_objects import sha

CONTROL = ROOT / 'runs/bgp-inline-capacity-controls-20261122-01'


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    calibration = json.loads((CONTROL / 'summary.json').read_text())
    if not calibration['guard_algorithm_source_identical'] or len(calibration['historical_controls']) != 10:
        raise RuntimeError('Capacity calibration incomplete')
    plan = json.loads((source / 'plan.json').read_text())
    for name, h in plan['files'].items():
        if sha(ROOT / name) != h:
            raise RuntimeError('Source drift: ' + name)
    raw = json.loads((source / 'raw-response.json').read_text())
    wire = json.loads((source / 'actions.json').read_text())
    if unique_json(raw['message']['content']) != wire:
        raise RuntimeError('Literal model output mismatch')
    candidate = apply(plan['parent'], wire)
    public, topology, base, _ = load_case(ROOT, plan['case_id'])
    guard = audit(candidate, public, topology, profile=PROFILE)
    with acquire(ROOT):
        out.mkdir(parents=True, exist_ok=False)
        for name in ('request.json', 'raw-response.json', 'actions.json'):
            (out / name).write_bytes((source / name).read_bytes())
        dump(out / 'ir.json', candidate)
        dump(out / 'guard.json', guard)
        target = out / 'configs'
        target.mkdir()
        files = {}
        for name, text in render(candidate, base).items():
            files[name] = target / (name + '.conf'); files[name].write_text(text)
        syntax = syntax_checker(files, topology, json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(out / 'syntax')).to_dict()
        dump(out / 'syntax.json', syntax)
        scope = check_protocols(topology, files, ['bgp'], fixed_asns=public['specification']['bgp']['asns'])
        dump(out / 'scope.json', scope)
        sources = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_inline_compiler_v3.py',
                   ROOT / 'src/a1_intent_routing/bgp_public_precheck_v3.py', source / 'plan.json']
        sources += [p for p in CONTROL.rglob('*') if p.is_file()]
        plan['files'].update({str(p.relative_to(ROOT)): sha(p) for p in sources})
        plan.update(compiler_version=COMPILER_VERSION, public_guard_version='bgp-public-necessary-capacity64-v3',
                    output_contract='bgp-inline-materialized-v3', source_generation=str(source),
                    reevaluation=True, new_model_calls=0)
        dump(out / 'plan.json', plan)
        dump(out / 'summary.json', {'compiler_version': COMPILER_VERSION, 'new_model_calls': 0,
             'raw_wire_schema_valid': True, 'raw_schema_valid': True, 'materialization_status': 'pass',
             'policy_count': len(candidate['policies']), 'source_generation': str(source),
             'public_guard_status': guard['status'], 'public_errors': [e['property'] for e in guard['errors']],
             'syntax_status': syntax['status'], 'scope_status': scope['status'],
             'candidate_hash': semantic_digest(candidate), 'lab_status': 'not_run',
             'full_verified_pass': False, 'primary_updated': False, 'reevaluation': True})
        print('Capacity-v3 materialization:', len(candidate['policies']), 'policies; guard', guard['status'],
              [e['property'] for e in guard['errors']], 'syntax', syntax['status'])


if __name__ == '__main__':
    main()
