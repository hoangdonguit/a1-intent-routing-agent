"""Recompile the one saved model output with proven uniform-policy folding."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_inline as source
from a1_intent_routing.bgp_inline_policy_v2 import apply, COMPILER_VERSION
from a1_intent_routing.bgp_inline_policy import policy_decisions
from a1_intent_routing.bgp_plan import unique_json, render, semantic_digest
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire

OUT = ROOT / 'runs/bgp-inline-rematerialized-20261122-01'
CONTROL = ROOT / 'runs/bgp-inline-controls-v2-20261122-01'


def decision(policy, prefix):
    return next((r['action'] for r in policy['rules'] if r['prefix'] == prefix), policy['default'])


def main():
    source.engine.OUT = source.OUT
    original = source.engine.checked()
    calibration = json.loads((CONTROL / 'summary.json').read_text())
    if not all(c['byte_exact'] for c in calibration['controls']) or calibration['explicit_deny_batfish'] != 'fail':
        raise RuntimeError('Compiler controls not calibrated')
    raw = json.loads((source.OUT / 'raw-response.json').read_text())
    wire = json.loads((source.OUT / 'actions.json').read_text())
    if unique_json(raw['message']['content']) != wire:
        raise RuntimeError('Output differs from saved raw generation')
    candidate = apply(original['parent'], wire)
    expected = {}
    for action in wire['actions']:
        if action['op'] != 'set_peer_policy':
            raise RuntimeError('This exact output proof expects only peer-policy decisions')
        expected[(action['device_id'], action['peer_id'], action['direction'])] = action['policy']
    policies = {p['id']: p for p in candidate['policies']}
    rows = []
    for (node, peer_id, direction), chosen in expected.items():
        peer = next(p for d in candidate['devices'] if d['id'] == node for p in d['peers'] if p['id'] == peer_id)
        compiled = policy_decisions(policies[peer[direction]])
        prefixes = {r['prefix'] for p in (chosen, compiled) for r in p['rules']}
        other = next('198.18.' + str(i) + '.0/24' for i in range(256) if '198.18.' + str(i) + '.0/24' not in prefixes)
        probes = sorted(prefixes | {other})
        if any(decision(chosen, p) != decision(compiled, p) for p in probes):
            raise RuntimeError('Policy decision changed by compiler')
        rows.append({'device': node, 'peer_id': peer_id, 'direction': direction,
                     'equivalent_prefix_classes_checked': probes})
    def skeleton(plan):
        value = deepcopy(plan)
        value.pop('policies')
        for device in value['devices']:
            for peer in device['peers']:
                peer.pop('import'); peer.pop('export')
        return value
    if skeleton(candidate) != skeleton(original['parent']):
        raise RuntimeError('Compiler changed a non-policy network decision')
    with acquire(ROOT):
        OUT.mkdir(exist_ok=False)
        dump(OUT / 'actions.json', wire)
        dump(OUT / 'ir.json', candidate)
        dump(OUT / 'equivalence.json', {'status': 'pass', 'bindings': rows,
             'proof': 'Exact-prefix ordered rules partition into listed prefixes and one complement class; default applies to every other prefix.'})
        public, topology, base, _ = load_case(ROOT, original['case_id'])
        report = audit(candidate, public, topology, profile=PROFILE)
        dump(OUT / 'guard.json', report)
        target = OUT / 'configs'
        target.mkdir()
        files = {}
        for name, text in render(candidate, base).items():
            files[name] = target / (name + '.conf')
            files[name].write_text(text)
        syntax = syntax_checker(files, topology,
            json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(OUT / 'syntax')).to_dict()
        dump(OUT / 'syntax.json', syntax)
        scope = check_protocols(topology, files, ['bgp'], fixed_asns=public['specification']['bgp']['asns'])
        dump(OUT / 'scope.json', scope)
        paths = [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_inline_policy_v2.py',
                 source.OUT / 'plan.json', source.OUT / 'raw-response.json', source.OUT / 'actions.json']
        paths += [p for p in CONTROL.rglob('*') if p.is_file()]
        plan = dict(original)
        plan['files'] = dict(original['files'])
        plan['files'].update({str(p.relative_to(ROOT)): source.engine.old.pair.sha(p) for p in paths})
        plan.update(compiler_version=COMPILER_VERSION, source_generation=str(source.OUT), new_model_calls=0)
        dump(OUT / 'plan.json', plan)
        dump(OUT / 'summary.json', {'compiler_version': COMPILER_VERSION, 'new_model_calls': 0,
             'source_generation': str(source.OUT), 'raw_wire_schema_valid': True, 'materialization_status': 'pass',
             'policy_count': len(candidate['policies']), 'equivalence': 'pass',
             'candidate_hash': semantic_digest(candidate), 'public_guard_status': report['status'],
             'public_errors': [e['property'] for e in report['errors']], 'syntax_status': syntax['status'],
             'scope_status': scope['status'], 'lab_status': 'not_run', 'full_verified_pass': False,
             'primary_updated': False})
        print('Saved output recompiled; policies', len(candidate['policies']), 'guard', report['status'],
              'errors', [e['property'] for e in report['errors']], 'syntax', syntax['status'], flush=True)


if __name__ == '__main__':
    main()
