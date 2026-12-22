"""Saved-initial dev diagnostic; new eligibility, unchanged grader and verdicts."""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import bgp_object_study as engine
from a1_intent_routing.bgp_mixed_eligibility import VERSION, eligibility, terminal, repair_payload
from a1_intent_routing.bgp_object_controller import candidate_identity
from a1_intent_routing.bgp_plan import render, digest, unique_json
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.context import ContextGuard

OLD = ROOT / 'runs/bgp-object-study-20261122-01'
OUT = ROOT / 'runs/bgp-mixed-study-20261122-01'


def prepare():
    old_manifest = engine.checked(OLD)
    old_state = json.loads((OLD / 'state.json').read_text())
    if old_state.get('inflight') or old_state.get('restore', {}).get('status') != 'pass':
        raise RuntimeError('Old run must be idle, audited, and restored')
    if len(old_state['controls']) != 10 or not all(c['calibrated'] for c in old_state['controls'].values()):
        raise RuntimeError('Need ten successful calibrated controls')
    cid = 'dev_ebgp_prefix_01'
    _, _, base, _ = load_case(ROOT, cid)
    initial = old_manifest['requests'][cid]['payload']
    trajectories = {}
    reuse_files = {OLD / 'manifest.json', OLD / 'manifest.sha256', OLD / 'state.json'}
    for control in old_state['controls'].values():
        result_path = Path(control['result'])
        reuse_files.update(p for p in result_path.parent.rglob('*') if p.is_file())
    for method in ('B1', 'A1', 'A2'):
        source_method = 'A1' if method == 'A1' else 'B1'
        source_key = f'{cid}--{source_method}--0'
        rounds = old_state['trajectories'][source_key]['rounds']
        if len(rounds) != 1:
            raise RuntimeError('Saved-initial diagnostic requires exactly one observed initial')
        record = deepcopy(rounds[0])
        directory = OLD / 'trajectories' / source_key / 'round-0'
        payload = json.loads((directory / 'payload.json').read_text())
        raw = json.loads((directory / 'raw-response.json').read_text())
        if payload != initial or unique_json(raw['message']['content']) != record['plan']:
            raise RuntimeError('Initial payload/model decisions do not match')
        if candidate_identity(record['plan'], record['content']) != record['candidate_hash']:
            raise RuntimeError('Candidate identity differs')
        for name, text in render(record['plan'], base).items():
            if (directory / 'configs' / (name + '.conf')).read_text() != text:
                raise RuntimeError('Saved initial config differs from renderer')
        decision = eligibility(record['evaluation'])
        if not decision['eligible']:
            raise RuntimeError('Initial not eligible: ' + decision['reason'])
        record.update(reused_initial=True, reused_source=str(directory.relative_to(ROOT)))
        key = f'{cid}--{method}--0'
        reason = terminal(method, 0, record['evaluation'], record['candidate_hash'], [])
        trajectories[key] = {'rounds': [record], 'terminal': reason}
        if reason:
            trajectories[key]['status'] = record['evaluation']['status']
        else:
            request = repair_payload(initial, [record], method, base)
            if not ContextGuard(ROOT).measure(request)['within_budget']:
                raise RuntimeError('Repair context does not fit: ' + method)
        reuse_files.update(p for p in directory.rglob('*') if p.is_file())
    # This is a new diagnostic, not re-opening any old terminal trajectory.
    OUT.mkdir(parents=True, exist_ok=False)
    manifest = deepcopy(old_manifest)
    manifest.update(version=VERSION, cases=[cid], repeats=1, trajectories=3,
                    requests={cid: old_manifest['requests'][cid]},
                    scope='saved-initial BGP01 diagnostic, not an independent 8-dev comparison',
                    max_new_generations=10,
                    initial_provenance='B1/A1 saved own initial; A2 shares saved B1 initial with identical payload and candidate; no fresh initial claim',
                    stop='pass/unknown environment/coverage-only/disagreement/stagnation/5 repairs',
                    coverage='Only evidenced native failures alongside the known coverage exception are repairable; aggregate E unchanged')
    manifest['files'].update({str(p.resolve().relative_to(ROOT)): engine.sha(p)
                              for p in reuse_files | {Path(__file__).resolve(), ROOT / 'ops/bgp_object_study.py',
                              ROOT / 'src/a1_intent_routing/bgp_mixed_eligibility.py'}})
    dump(OUT / 'manifest.json', manifest)
    (OUT / 'manifest.sha256').write_text(engine.sha(OUT / 'manifest.json') + '\n')
    dump(OUT / 'state.json', {'trajectories': trajectories, 'controls': old_state['controls'],
                             'calls_started': 0, 'reused_initial_records': 3,
                             'restore': old_state['restore']})
    print('Prepared mixed-coverage diagnostic. Reused 10 calibrated controls and saved initials; zero new calls.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'resume', 'stop', 'status'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
    elif args.action == 'status':
        print((OUT / 'state.json').read_text())
    elif args.action == 'check':
        engine.checked(OUT)
        print('New diagnostic and reused evidence hashes verified; no generation.')
    else:
        if args.action == 'resume':
            (OUT / 'STOP').unlink(missing_ok=True)
        engine.terminal = terminal
        engine.repair_payload = repair_payload
        engine.run(OUT, False, 2)


if __name__ == '__main__':
    main()
