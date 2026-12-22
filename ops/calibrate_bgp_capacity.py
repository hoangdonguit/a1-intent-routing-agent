"""Calibration for expanded global capacity; routing checks stay unchanged."""
from copy import deepcopy
import inspect
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_inline_compiler_v3 import apply, render, COMPILER_VERSION
from a1_intent_routing.bgp_inline_policy import VERSION, policy_decisions
from a1_intent_routing.bgp_public_precheck import audit as old_audit, PROFILE
from a1_intent_routing.bgp_public_precheck_v3 import audit
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire

OUT = ROOT / 'runs/bgp-inline-capacity-controls-20261122-01'


def main():
    if inspect.getsource(audit) != inspect.getsource(old_audit):
        raise RuntimeError('Necessary-condition algorithm changed')
    with acquire(ROOT):
        OUT.mkdir(exist_ok=False)
        old = json.loads((ROOT / 'runs/bgp-object-study-20261122-01/manifest.json').read_text())
        rows = []
        for control in old['controls']:
            directory = Path(control['configs'])
            plan = json.loads((directory.parent / 'plan.json').read_text())
            public, topology, base, _ = load_case(ROOT, control['case_id'])
            policies = {p['id']: p for p in plan['policies']}
            actions = [{'op': 'set_peer_policy', 'device_id': d['id'], 'peer_id': p['id'],
                        'direction': direction, 'policy': policy_decisions(policies[p[direction]])}
                       for d in plan['devices'] for p in d['peers'] for direction in ('import', 'export') if p[direction] != 'none']
            candidate = plan
            for i in range(0, len(actions), 24):
                candidate = apply(candidate, {'version': VERSION, 'actions': actions[i:i + 24]})
            if not all(text == (directory / (name + '.conf')).read_text() for name, text in render(candidate, base).items()):
                raise RuntimeError('Historical config changed: ' + control['label'])
            before, after = old_audit(plan, public, topology, profile=PROFILE), audit(plan, public, topology, profile=PROFILE)
            before.pop('version'); after.pop('version')
            if before != after:
                raise RuntimeError('Guard changed a historical result')
            rows.append({'label': control['label'], 'byte_exact': True, 'guard_unchanged_except_version': True})
        entry = next(c for c in old['controls'] if c['case_id'] == 'dev_ebgp_prefix_01')
        original = json.loads((Path(entry['configs']).parent / 'plan.json').read_text())
        expanded = deepcopy(original)
        expanded['policies'] += [{'id': 'unused' + str(i), 'rules': [], 'default': 'deny'} for i in range(7)]
        public, topology, base, directory = load_case(ROOT, 'dev_ebgp_prefix_01')
        raw = json.loads((directory / 'oracle.json').read_text())
        oracle = CaseOracle.from_dict({k: v for k, v in raw.items() if k != 'prefix_checks'}, topology)
        outcomes = []
        for label, plan, expected in [('positive9', expanded, 'pass'), ('deny10', apply(expanded, {'version': VERSION, 'actions': [
            {'op': 'set_peer_policy', 'device_id': d['id'], 'peer_id': p['id'], 'direction': 'export',
             'policy': {'rules': [], 'default': 'deny'}} for d in expanded['devices'] for p in d['peers']]}), 'fail')]:
            target = OUT / label
            target.mkdir()
            dump(target / 'ir.json', plan)
            configs = render(plan, base)
            if label == 'positive9' and not all(text == (Path(entry['configs']) / (n + '.conf')).read_text() for n, text in configs.items()):
                raise RuntimeError('Unused policy projection changed positive config')
            files = {}
            for name, text in configs.items():
                files[name] = target / (name + '.conf'); files[name].write_text(text)
            syntax = syntax_checker(files, topology, json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(target / 'syntax')).to_dict()
            dump(target / 'syntax.json', syntax)
            if syntax['status'] != 'pass':
                raise RuntimeError('Expanded syntax failed')
            bf = verify(topology, oracle, files, target / 'batfish', public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', []))
            dump(target / 'batfish.json', bf)
            if bf['status'] != expected:
                raise RuntimeError('Expanded Batfish control mismatch')
            outcomes.append({'label': label, 'policies': len(plan['policies']), 'syntax': syntax['status'], 'batfish': bf['status']})
        dump(OUT / 'summary.json', {'compiler_version': COMPILER_VERSION, 'historical_controls': rows,
             'capacity_controls': outcomes, 'new_model_calls': 0, 'new_lab_evaluations': 0,
             'guard_algorithm_source_identical': True})
        print('10 historical controls unchanged; global9 positive PASS/global10 deny FAIL offline. No model calls.')


if __name__ == '__main__':
    main()
