"""Read-only primary-run metrics; stopped agent trajectories remain incomplete."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(Path(path).read_text())


def public_case_path(root, case_id, split):
    matches = [e for e in read(root/'data/benchmark/manifest.json')['entries']
               if e['case_id'] == case_id and e['split'] == split]
    if len(matches) != 1:
        raise ValueError('Unknown/ambiguous case in run split: '+case_id)
    return root/matches[0]['path']/'public.json'


def regression(record, expected):
    checks = record.get('evaluation', {}).get('checks', [])
    lab = [c for c in checks if c.get('tool') == 'lab_ping_tester' and c['property'].startswith('regression.')]
    # Both reachability and path evidence for every public regression flow.
    if not expected:
        return 'not_applicable'
    if any(c['status'] == 'fail' for c in lab):
        return 'breakage'
    if len(lab) == expected * 2 and all(c['status'] == 'pass' and c.get('evidence') for c in lab):
        return 'preserved_lab'
    return 'unavailable'


def syntax(record):
    reports = record.get('evaluation', {}).get('reports', [])
    tool = next((r for r in reports if r.get('tool') == 'syntax_checker'), None)
    if tool:
        return tool['status']
    checks = [c for c in record.get('evaluation', {}).get('checks', []) if c.get('tool') == 'syntax_checker']
    if checks:
        return 'pass' if all(c['status'] == 'pass' for c in checks) else 'fail'
    return 'unavailable'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    args.out.mkdir(parents=True, exist_ok=False)
    rows = read(args.run / 'results.json')
    manifest = read(args.run/'manifest.json')
    inputs = {args.run / 'results.json'}
    detailed = []
    for trial in rows:
        records = []
        for path in trial.get('rounds', []):
            path = Path(path)
            inputs.add(path)
            records.append(read(path))
        if trial['method'] == 'B0' and 'evaluation' in trial:
            # SyNET stores its single solve/evaluation directly in the summary.
            # This is not an inferred LLM generation or repair round.
            records = [trial]
        case = public_case_path(root, trial['case_id'], manifest['split'])
        inputs.add(case)
        public = read(case)
        expected = len(public['specification'].get('regression_indices', []))
        terminal = records[-1] if records else {}
        entry = {k: trial[k] for k in ('case_id', 'task_group', 'method', 'repeat', 'status')}
        entry.update(repair_count=trial.get('repair_count'), cumulative=trial.get('cumulative'),
                     syntax_initial=syntax(records[0]) if records else 'unavailable',
                     syntax_final=syntax(terminal), regression_expected_flows=expected,
                     regression_final=regression(terminal, expected),
                     repair_success=bool(records and records[0]['evaluation']['status'] == 'fail' and trial['status'] == 'pass'),
                     initial_failed=bool(records and records[0]['evaluation']['status'] == 'fail'))
        if trial['method'] == 'B0':
            entry['synet_timing'] = {k: trial.get(k) for k in ('solver_seconds', 'adapter_seconds', 'verifier_seconds', 'total_seconds')}
            entry['tokens'] = 'not_applicable'
        milestones = {}
        for budget in (1, 3, 5):
            if trial['method'] == 'B0':
                milestones[str(budget)] = {'status': 'not_applicable', 'cumulative_observed': None}
                continue
            observed = [r for r in records if r.get('repair_index', 0) <= budget]
            final = observed[-1] if observed else {}
            status = final.get('evaluation', {}).get('status', 'unavailable')
            stopped_pass = status == 'pass'
            reached = any(r.get('repair_index') == budget for r in observed)
            baseline = trial['method'] in ('B0', 'B1')
            # Do not extrapolate repairs after an environment stop.
            available = stopped_pass or reached or baseline
            milestones[str(budget)] = {'status': status if available else 'unavailable_stopped_early',
                 'last_observed_repair': final.get('repair_index'),
                 'cumulative_observed': final.get('cumulative'),
                 'regression': regression(final, expected)}
        entry['milestones'] = milestones
        detailed.append(entry)
    grouped = []
    for method in sorted({r['method'] for r in detailed}):
        for group in ['all', 'static', 'ospf', 'ebgp_prefix', 'path_regression']:
            subset = [r for r in detailed if r['method'] == method and (group == 'all' or r['task_group'] == group)]
            successful = [r['repair_count'] for r in subset if r['status'] == 'pass' and r['repair_count'] is not None]
            repairs = [r['repair_count'] for r in subset if r['repair_count'] is not None]
            applicable = [r for r in subset if r['regression_expected_flows']]
            grouped.append({'method': method, 'task_group': group, 'denominator': len(subset),
                'status': dict(Counter(r['status'] for r in subset)),
                'syntax_initial': dict(Counter(r['syntax_initial'] for r in subset)),
                'syntax_final': dict(Counter(r['syntax_final'] for r in subset)),
                'mean_repairs_all_observed': statistics.mean(repairs) if repairs else None,
                'repairs_available_n': len(repairs),
                'mean_repairs_success': statistics.mean(successful) if successful else None,
                'regression_denominator': len(applicable),
                'regression': dict(Counter(r['regression_final'] for r in applicable)),
                'intent_and_regression_pass': sum(r['status'] == 'pass' and r['regression_final'] == 'preserved_lab' for r in applicable),
                'initial_failed_n': sum(r['initial_failed'] for r in subset),
                'repair_success_n': sum(r['repair_success'] for r in subset),
                'milestones': {str(b): dict(Counter(r['milestones'][str(b)]['status'] for r in subset)) for b in (1, 3, 5)}})
    hashes = {str(p.resolve()): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    summary = {'scope': 'immutable primary, no regrading; regression lab evidence separate from full intent pass',
               'run': str(args.run.resolve()), 'trials': len(detailed), 'groups': grouped,
               'notes': ['missing metrics remain null', 'B0 unsupported not LLM fail',
                         'no new CI here; pair/case-cluster bootstrap remains in existing primary reports',
                         'milestone costs are only costs actually observed, never imputed after environment stop'],
               'source_sha256': hashes}
    (args.out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    (args.out/'trials.json').write_text(json.dumps(detailed, ensure_ascii=False, indent=2)+'\n')
    print(args.out/'summary.json')


if __name__ == '__main__':
    main()
