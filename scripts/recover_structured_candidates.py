"""Exact 76 planned structured endpoints: fresh BF + archived exact-config lab.

Separate re-evaluation/sensitivity, never primary replacement or agent resume.
No model/solver/root, no new lab observations or inferred repair rounds.
"""
import argparse
from collections import Counter
from copy import deepcopy
import csv
import json
from pathlib import Path

from replay_bgp_calibration import ROOT, sha, dump, canonical_prefix_ids
from a1_intent_routing.batfish import ADAPTER_VERSION, verify
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.evaluation import combine
from a1_intent_routing.evaluator_health import require_batfish, batfish_incident
from a1_intent_routing.one_pass import parse_configs
from a1_intent_routing.run_lock import acquire

CSV = ROOT/'results/evaluator-resolution-20261113/recovery-plan.csv'
PRIMARY = ROOT/'runs/evaluation-official-structured-continuation-02'
CERTIFICATE = ROOT/'runs/acceptance-20261114/ebgp-parity-v3-canonical/summary.json'


def read(path):
    return json.loads(Path(path).read_text())


def config_hashes(directory):
    return {p.name: sha(p) for p in sorted(Path(directory).glob('*.conf'))}


def prepare(out, group='service'):
    listed = list(csv.DictReader(CSV.open()))
    assert len(listed) == 76
    if group == 'nonservice':
        service_keys = {(r['case_id'], r['method'], int(r['repeat'])) for r in listed}
        listed = []
        for trial in read(PRIMARY/'results.json'):
            key = trial['case_id'], trial['method'], trial['repeat']
            if trial['status'] != 'environment_error' or key in service_keys:
                continue
            record = Path(trial['rounds'][-1])
            index = read(record)['repair_index']
            source = record.parent/'candidate'
            listed.append({'case_id': key[0], 'method': key[1], 'repeat': key[2],
                'source': str(source), 'candidate_hashes': json.dumps(config_hashes(source)),
                'parent_record': str(record), 'parent_summary': str(PRIMARY/f'{key[0]}-{key[1]}-{key[2]}'/'summary.json'),
                'parent_results_sha256': sha(PRIMARY/'results.json'), 'terminal_repair_index': index,
                'remaining_repairs': 5-index})
        assert len(listed) == 9
    assert read(CERTIFICATE)['calibrated']
    assert read(CERTIFICATE)['current_adapter_sha256'] == sha(ROOT/'src/a1_intent_routing/batfish.py')
    inputs = []
    protected = {CSV, PRIMARY/'results.json', PRIMARY/'manifest.json', CERTIFICATE}
    current_image = read(ROOT/'labs/triangle3/images.lock.json')
    assert read(PRIMARY/'manifest.json')['tools']['frr'] == current_image
    manifest = read(ROOT/'data/benchmark/manifest.json')
    seen = set()
    for row in listed:
        key = row['case_id'], row['method'], int(row['repeat'])
        assert key not in seen
        seen.add(key)
        assert sha(PRIMARY/'results.json') == row['parent_results_sha256']
        candidate = Path(row['source'])
        expected = json.loads(row['candidate_hashes'])
        assert config_hashes(candidate) == expected
        record_path = Path(row['parent_record'])
        record = read(record_path)
        original = record['evaluation']
        assert original['status'] == 'environment_error'
        reports = {r['tool']: r for r in original['reports']}
        assert reports['syntax_checker']['status'] == 'pass'
        assert reports['lab_ping_tester']['status'] in ('pass', 'fail')
        assert not reports['lab_ping_tester'].get('unsupported')
        frozen = record_path.parent/('verification' if row['method'] == 'B0' else 'evaluation')/'configs'
        assert config_hashes(frozen) == expected
        if row['method'] != 'B0':
            raw = record_path.parent/'raw-response.json'
            parsed = parse_configs(read(raw), sorted(p.stem for p in candidate.glob('*.conf')))
            assert all((candidate/(name+'.conf')).read_text() == text for name, text in parsed.items())
            protected.add(raw)
        public, _, topology, _ = load_public(ROOT, row['case_id'], 'evaluation')
        case = ROOT/next(e['path'] for e in manifest['entries'] if e['case_id'] == row['case_id'])
        oracle = read(case/'oracle.json')
        flows = [*oracle['checks'], *oracle.get('regression_checks', [])]
        checks = reports['lab_ping_tester']['checks']
        observed = {c.get('property_id') for c in checks}
        for index, flow in enumerate(flows):
            assert f'traffic:{index}:reachability' in observed
            if flow.get('required_path'):
                assert f'traffic:{index}:path' in observed
        for report in (reports['syntax_checker'], reports['lab_ping_tester']):
            assert report['checks']
            for check in report['checks']:
                assert check.get('evidence')
                for path in check['evidence']:
                    path = Path(path)
                    assert path.is_file(), 'Missing archived evidence: '+str(path)
                    protected.add(path)
        protected.update([record_path, Path(row['parent_summary']), case/'public.json', case/'oracle.json', case/public['topology']])
        protected.update(candidate.glob('*.conf'))
        protected.update(frozen.glob('*.conf'))
        inputs.append({'case_id': key[0], 'method': key[1], 'repeat': key[2],
                       'candidate': str(candidate), 'parent_record': str(record_path),
                       'candidate_sha256': expected, 'parent_repair_index': row['terminal_repair_index'],
                       'remaining_repairs_not_generated': int(row['remaining_repairs'])})
    sources = [*sorted((ROOT/'src').rglob('*.py')), ROOT/'scripts/recover_structured_candidates.py',
               ROOT/'scripts/replay_bgp_calibration.py', ROOT/'scripts/benchmark_evaluator.py', ROOT/'configs/batfish.json', ROOT/'labs/triangle3/images.lock.json']
    out.mkdir(parents=True, exist_ok=False)
    plan = {'version': 'structured-saved-endpoints-v3', 'adapter_version': ADAPTER_VERSION,
            'scope': f'{len(inputs)} predeclared terminal candidates ({group}); fresh Batfish + archived exact-config syntax/lab; not full resumed trajectories',
            'group': group, 'planned': len(inputs),
            'primary_unchanged': True, 'inputs': inputs,
            'remaining_repairs_not_generated': sum(r['remaining_repairs_not_generated'] for r in inputs),
            'protected_sha256': {str(p.resolve()): sha(p) for p in protected},
            'code_sha256': {str(p): sha(p) for p in sources}, 'index_sha256': sha(ROOT/'.git/index')}
    dump(out/'plan.json', plan)
    print('PREPARED', len(inputs), 'endpoints; missing repairs', plan['remaining_repairs_not_generated'])


def execute(plan_path, out):
    plan = read(plan_path)
    planned = 9 if plan.get('group') == 'nonservice' else 76
    assert len(plan['inputs']) == planned and plan['adapter_version'] == ADAPTER_VERSION
    for group in ('protected_sha256', 'code_sha256'):
        assert all(sha(p) == h for p, h in plan[group].items()), 'Frozen recovery input/source drift'
    assert sha(ROOT/'.git/index') == plan['index_sha256']
    out.mkdir(parents=True, exist_ok=False)
    dump(out/'plan.json', plan)
    entries = read(ROOT/'data/benchmark/manifest.json')['entries']
    rows = []
    error = None
    try:
        require_batfish(ROOT, out/'health')
        for item in plan['inputs']:
            label = f"{item['case_id']}-{item['method']}-{item['repeat']}"
            target = out/label
            target.mkdir()
            parent = Path(item['parent_record'])
            record = read(parent)
            reports = deepcopy([r for r in record['evaluation']['reports'] if r['tool'] != 'batfish_verifier'])
            public, _, topology, _ = load_public(ROOT, item['case_id'], 'evaluation')
            directory = ROOT/next(e['path'] for e in entries if e['case_id'] == item['case_id'])
            raw = read(directory/'oracle.json')
            oracle = CaseOracle.from_dict({k:v for k,v in raw.items() if k != 'prefix_checks'}, topology)
            configs = {p.stem:p for p in Path(item['candidate']).glob('*.conf')}
            bf = verify(topology, oracle, configs, target/'batfish', public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', []))
            reports.append(canonical_prefix_ids(bf))
            result = combine(reports)
            result['re_evaluation'] = dict(item, adapter_version=ADAPTER_VERSION, lab='archived exact-config observation, NOT newly run', model_calls=0, primary_replacement=False)
            dump(target/'result.json', result)
            rows.append(dict(item, status=result['status'], result=str((target/'result.json').resolve()), disagreements=len(result['disagreements'])))
            dump(out/'progress.json', rows)
            print(label, result['status'], flush=True)
            if batfish_incident({'evaluation': result}):
                raise RuntimeError('Batfish transport/service failure: stop, no retry')
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
        raise
    finally:
        intact = all(sha(p) == h for p,h in plan['protected_sha256'].items())
        dump(out/'summary.json', {'version': plan['version'], 'adapter_version': ADAPTER_VERSION,
             'scope': plan['scope'], 'planned': planned, 'completed': len(rows), 'first_error': error,
             'complete': len(rows) == planned and error is None and intact,
             'counts': dict(Counter(r['status'] for r in rows)),
             'by_method': {m: dict(Counter(r['status'] for r in rows if r['method'] == m)) for m in ['B0','B1','A1','A2']},
             'remaining_repairs_not_generated': plan['remaining_repairs_not_generated'],
             'model_solver_calls': 0, 'new_lab_runs': 0, 'original_inputs_unchanged': intact,
             'records': rows})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare', 'run'])
    p.add_argument('--plan', type=Path)
    p.add_argument('--group', choices=['service', 'nonservice'], default='service', help='Prepare all76service or all9remaining original environment endpoints; never select by outcome')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.action == 'run' and not args.plan:
        p.error('--plan required')
    with acquire(ROOT):
        if args.action == 'prepare':
            prepare(args.out.resolve(), args.group)
        else:
            execute(args.plan.resolve(), args.out.resolve())


if __name__ == '__main__':
    main()
