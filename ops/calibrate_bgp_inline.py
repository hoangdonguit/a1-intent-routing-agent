"""Compiler calibration only: historical byte-exact controls plus explicit deny."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_inline_policy import apply, policy_decisions, VERSION
from a1_intent_routing.bgp_plan import render
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire

OUT = ROOT / 'runs/bgp-inline-controls-20261122-01'


def main():
    with acquire(ROOT):
        OUT.mkdir(exist_ok=False)
        old = json.loads((ROOT / 'runs/bgp-object-study-20261122-01/manifest.json').read_text())
        rows = []
        for control in old['controls']:
            source = Path(control['configs'])
            plan = json.loads((source.parent / 'plan.json').read_text())
            public, topology, base, directory = load_case(ROOT, control['case_id'])
            policies = {p['id']: p for p in plan['policies']}
            actions = []
            for device in plan['devices']:
                for peer in device['peers']:
                    for direction in ('import', 'export'):
                        if peer[direction] != 'none':
                            actions.append({'op': 'set_peer_policy', 'device_id': device['id'],
                                'peer_id': peer['id'], 'direction': direction,
                                'policy': policy_decisions(policies[peer[direction]])})
            # A transaction is capped at 24 actions; split calibration batches only.
            candidate = plan
            for i in range(0, len(actions), 24):
                candidate = apply(candidate, {'version': VERSION, 'actions': actions[i:i + 24]})
            configs = render(candidate, base)
            exact = all(text == (source / (name + '.conf')).read_text() for name, text in configs.items())
            if not exact:
                raise RuntimeError('Compiler changed decisions/control config: ' + control['label'])
            rows.append({'label': control['label'], 'byte_exact': exact, 'native_expected': control['expected']})
        first = next(c for c in old['controls'] if c['case_id'] == 'dev_ebgp_prefix_01')
        plan = json.loads((Path(first['configs']).parent / 'plan.json').read_text())
        actions = [{'op': 'set_peer_policy', 'device_id': d['id'], 'peer_id': p['id'],
                    'direction': 'export', 'policy': {'rules': [], 'default': 'deny'}}
                   for d in plan['devices'] for p in d['peers']]
        candidate = apply(plan, {'version': VERSION, 'actions': actions})
        public, topology, base, directory = load_case(ROOT, 'dev_ebgp_prefix_01')
        target = OUT / 'explicit-deny'
        target.mkdir()
        dump(target / 'ir.json', candidate)
        dump(target / 'actions.json', {'version': VERSION, 'actions': actions})
        files = {}
        for name, text in render(candidate, base).items():
            files[name] = target / (name + '.conf')
            files[name].write_text(text)
        syntax = syntax_checker(files, topology,
                 json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(OUT / 'syntax')).to_dict()
        dump(OUT / 'syntax.json', syntax)
        if syntax['status'] != 'pass':
            raise RuntimeError('Explicit deny syntax calibration did not pass')
        raw = json.loads((directory / 'oracle.json').read_text())
        oracle = CaseOracle.from_dict({k: v for k, v in raw.items() if k != 'prefix_checks'}, topology)
        bf = verify(topology, oracle, files, OUT / 'batfish', public_spec=public['specification'],
                    prefix_checks=raw.get('prefix_checks', []))
        dump(OUT / 'batfish.json', bf)
        if bf['status'] != 'fail':
            raise RuntimeError('Wrong deny must fail routing, not be repaired or pass')
        dump(OUT / 'summary.json', {'version': VERSION, 'controls': rows,
             'explicit_deny_syntax': syntax['status'], 'explicit_deny_batfish': bf['status'],
             'new_lab_evaluations': 0, 'new_model_calls': 0,
             'claim': 'exact old controls preserve calibration; generated deny parsed and fails offline routing; no fresh native lab claim'})
        print('10 controls byte-exact; explicit deny syntax PASS/Batfish FAIL as expected. Zero model calls.')


if __name__ == '__main__':
    main()
