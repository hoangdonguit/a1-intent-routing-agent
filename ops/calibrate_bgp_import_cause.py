"""Manual causal controls only. Never model outputs, primary scores or lab claims."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_inline_fields import apply, VERSION
from a1_intent_routing.bgp_inline_compiler_v3 import render
from a1_intent_routing.bgp_inline_policy import policy_decisions
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.bgp_import_witness import build
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire

SOURCE = ROOT / 'runs/bgp-inline-address-field-repair-20261122-01'
LAB = ROOT / 'runs/bgp-inline-full-lab-20261122-01'
OUT = ROOT / 'runs/bgp-import-causal-controls-20261122-01'


def main():
    parent = json.loads((SOURCE / 'ir.json').read_text())
    state = json.loads((LAB / 'state.json').read_text())
    actual = json.loads(Path(state['completed']['A2']['result']).read_text())
    public, topology, base, directory = load_case(ROOT, 'dev_ebgp_prefix_01')
    witness = build(parent, topology, public, actual)
    policies = {p['id']: p for p in parent['policies']}
    imports = []
    for cut in witness['import_cut_witnesses']:
        prefix = cut['prefix']
        for row in cut['all_direct_receiver_imports_deny']:
            policy = policy_decisions(policies[row['bound_policy']])
            changed = deepcopy(policy)
            for rule in changed['rules']:
                if rule['prefix'] == prefix:
                    rule['action'] = 'permit'
                    break
            imports.append({'op': 'set_peer_policy', 'device_id': row['device'],
                            'peer_id': row['peer_id'], 'direction': 'import', 'policy': changed})
    bf = next(r for r in actual['reports'] if r['tool'] == 'batfish_verifier')
    gaps = next(e['observed'] for e in bf['errors'] if e['property'] == 'bgp_origination_coverage')
    removals = []
    for device in sorted({g['device'] for g in gaps}):
        omitted = {g['prefix'] for g in gaps if g['device'] == device}
        original = next(d['originate'] for d in parent['devices'] if d['id'] == device)
        removals.append({'op': 'set_originate', 'device_id': device,
                         'prefixes': [p for p in original if p not in omitted]})
    raw = json.loads((directory / 'oracle.json').read_text())
    oracle = CaseOracle.from_dict({k: v for k, v in raw.items() if k != 'prefix_checks'}, topology)
    with acquire(ROOT):
        OUT.mkdir(exist_ok=False)
        rows = []
        for label, actions in [('import_only', imports), ('coverage_adaptation_only', removals), ('both', imports + removals)]:
            candidate = apply(parent, {'version': VERSION, 'actions': actions})
            target = OUT / label
            target.mkdir()
            dump(target / 'manual-actions.json', {'version': VERSION, 'actions': actions})
            dump(target / 'ir.json', candidate)
            files = {}
            for name, text in render(candidate, base).items():
                files[name] = target / (name + '.conf'); files[name].write_text(text)
            syntax = syntax_checker(files, topology, json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(target / 'syntax')).to_dict()
            dump(target / 'syntax.json', syntax)
            if syntax['status'] != 'pass':
                raise RuntimeError('Control syntax not pass')
            result = verify(topology, oracle, files, target / 'batfish', public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', []))
            dump(target / 'batfish.json', result)
            row = {'label': label, 'syntax': syntax['status'], 'batfish': result['status'],
                   'failed_properties': [e['property'] for e in result['errors']], 'model_output': False,
                   'new_model_calls': 0, 'full_verified_pass': False, 'lab_status': 'not_run'}
            rows.append(row)
            dump(OUT / 'summary.json', {'scope': 'manual causal controls, not agent repair or primary evaluation',
                'controls': rows, 'primary_updated': False, 'new_model_calls': 0, 'new_lab_evaluations': 0})
            print(label, result['status'], row['failed_properties'], flush=True)


if __name__ == '__main__':
    main()
