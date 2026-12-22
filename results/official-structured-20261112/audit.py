"""Read-only official structured audit; writes derived tables beside this script.
Run: python3 results/official-structured-20261112/audit.py
No model, Docker, lab, index or source artifact mutation.
"""
import collections
import csv
import datetime
import hashlib
import itertools
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.analysis import paired_bootstrap
OUT = Path(__file__).resolve().parent
RUN = ROOT / 'runs/evaluation-official-structured-continuation-02'
FREEZE = ROOT / 'runs/evaluation-peering-parity-20261112-01'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    p = Path(path)
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def checks(e):
    # Gate failures store checks only under reports; combined evaluations also
    # copy them to the top level. Never count the copied checks twice.
    if 'checks' in e:
        return e['checks']
    reported = [dict(c, tool=c.get('tool', r.get('tool'))) for r in e.get('reports', []) for c in r.get('checks', [])]
    return reported or e.get('errors', [])


def brief(c):
    return {k: c.get(k) for k in ('tool', 'property', 'property_id', 'device', 'status', 'observed', 'evidence')}


def total_known(values):
    values = list(values)
    return sum(values) if values and all(isinstance(v, (int, float)) for v in values) else None


def export_csv(name, rows):
    with (OUT / name).open('w') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    manifest = read(RUN / 'manifest.json')
    rows = read(RUN / 'results.json')
    expected = {(c, m, r) for c, m, r in itertools.product(manifest['cases'], manifest['methods'], range(manifest['repeats']))}
    keys = [(r['case_id'], r['method'], r['repeat']) for r in rows]
    integrity = {
        'source_run': rel(RUN), 'results_sha256': sha(RUN / 'results.json'),
        'manifest_equal_frozen': manifest == read(FREEZE / 'structured-manifest/manifest.json'),
        'git_index_equal_frozen': sha(ROOT / '.git/index') == read(FREEZE / 'snapshot.json')['git_index_sha256'],
        'manifest_file_differences': [n for n, h in manifest['hashes'].items() if not (ROOT / n).is_file() or sha(ROOT / n) != h],
        'frozen_file_differences': [n for n, h in read(FREEZE / 'snapshot.json')['hashes'].items() if not (ROOT / n).is_file() or sha(ROOT / n) != h],
        'planned': len(expected), 'results_count': len(rows),
        'duplicate_keys': [k for k, n in collections.Counter(keys).items() if n > 1],
        'missing_keys': sorted(expected - set(keys)), 'unexpected_keys': sorted(set(keys) - expected),
        'summary_mismatches': [], 'broken_trial_links': [], 'missing_records': [],
        'missing_evidence': [], 'metric_mismatches': [], 'record_status_mismatches': [],
        'origins': {}, 'continuation_errors': [], 'symlink_count': 0, 'unique_resolved_trial_directories': 0,
        'run_summary_exists': (RUN / 'summary.json').exists(),
    }
    origins = collections.Counter()
    resolved = []
    trials, envs = [], []
    for r in rows:
        name = f"{r['case_id']}-{r['method']}-{r['repeat']}"
        d = RUN / name
        integrity['symlink_count'] += int(d.is_symlink())
        if not (d / 'summary.json').is_file():
            integrity['broken_trial_links'].append(name)
            continue
        resolved.append(str(d.resolve()))
        origins[rel(d.resolve().parent)] += 1
        if read(d / 'summary.json') != r:
            integrity['summary_mismatches'].append(name)
        evaluations = []
        records = []
        for path in r.get('rounds', []):
            if not Path(path).is_file():
                integrity['missing_records'].append(path)
                continue
            record = read(path)
            records.append(record)
            evaluations.append((path, record.get('evaluation', {})))
        if r['method'] == 'B0' and 'evaluation' in r:
            evaluations.append((str(d.resolve() / 'summary.json'), r['evaluation']))
        if records and records[-1].get('evaluation', {}).get('status') != r['status']:
            integrity['record_status_mismatches'].append(name)
        for path, e in evaluations:
            for c in checks(e):
                for evidence in c.get('evidence', []):
                    if not Path(evidence).exists():
                        integrity['missing_evidence'].append({'trial': name, 'path': evidence})
        syntax = [next((x for x in e.get('reports', []) if x.get('tool') == 'syntax_checker'), None) for _, e in evaluations]
        syntax_pass = sum(x is not None and x.get('status') == 'pass' for x in syntax)
        first = next((brief(c) for _, e in evaluations for c in checks(e) if c.get('status') != 'pass'), None)
        if first is None:
            first = next(({'tool': 'combiner', 'property': 'disagreement', 'evidence': [rel(path)]} for path, e in evaluations if e.get('disagreements')), None)
        cumulative = r.get('cumulative', {})
        for metric in ('input_tokens', 'output_tokens'):
            measured = total_known(rec.get('metrics', {}).get(metric) for rec in records)
            if records and measured != cumulative.get(metric):
                integrity['metric_mismatches'].append({'trial': name, 'metric': metric, 'records': measured, 'summary': cumulative.get(metric)})
        trial = {
            'case_id': r['case_id'], 'task_group': r['task_group'], 'method': r['method'], 'repeat': r['repeat'],
            'status': r['status'], 'generation_calls': r.get('generation_calls'), 'repair_count': r.get('repair_count'),
            'evaluations': len(evaluations), 'syntax_pass_rounds': syntax_pass, 'ever_syntax_pass': bool(syntax_pass),
            'first_error_tool': first.get('tool') if first else None,
            'first_error_property': first.get('property') if first else None,
            'first_error_device': first.get('device') if first else None,
            'first_error_evidence': json.dumps(first.get('evidence'), ensure_ascii=False) if first else None,
            'input_tokens': cumulative.get('input_tokens'), 'output_tokens': cumulative.get('output_tokens'),
            'llm_seconds': cumulative.get('llm_seconds'),
            'verifier_seconds': cumulative.get('verifier_seconds', r.get('verifier_seconds')),
            'trial_total_seconds': r.get('trial_total_seconds'), 'solver_seconds': r.get('solver_seconds'),
            'summary': rel(d.resolve() / 'summary.json'),
        }
        trials.append(trial)
        if r['status'] == 'environment_error':
            terminal = next(((path, e) for path, e in reversed(evaluations) if e.get('status') == 'environment_error'), None)
            path, e = terminal if terminal else (str(d / 'summary.json'), {})
            errors = [brief(c) for c in checks(e) if c.get('status') == 'environment_error']
            text = json.dumps(errors)
            if 'Connection refused' in text:
                cause = 'batfish_connection_refused'
            elif 'no bgp deterministic-med' in text:
                cause = 'batfish_parse_no_bgp_deterministic_med'
            elif 'ip route 192.168.3.0/24 192.168.3.10/32 1' in text:
                cause = 'batfish_parse_slash32_next_hop'
            elif e.get('disagreements'):
                cause = 'batfish_lab_disagreement'
            else:
                cause = 'unresolved'
            envs.append({'trial': name, 'case_id': r['case_id'], 'method': r['method'], 'repeat': r['repeat'], 'cause': cause,
                'record': rel(path), 'errors': errors, 'missing_tools': e.get('missing_tools'),
                'disagreements': [{'property_id': x['property_id'], 'observations': [brief(c) for c in x['observations']]} for x in e.get('disagreements', [])],
                'coexisting_candidate_failures': [brief(c) for c in checks(e) if c.get('status') == 'fail']})
    for parent in [RUN, ROOT / 'runs/evaluation-official-structured-continuation-01']:
        continuation = read(parent / 'continuation.json')
        if read(parent / 'manifest.json') != manifest:
            integrity['continuation_errors'].append(str(parent) + ': manifest mismatch')
        linked = continuation['completed_trials_linked']
        if len(linked) != len(set(linked)):
            integrity['continuation_errors'].append(str(parent) + ': duplicate linked trial')
        for name in linked:
            actual = parent / name
            expected_parent = Path(continuation['parent_run']) / name
            if not actual.is_symlink() or actual.resolve() != expected_parent.resolve() or not (actual / 'summary.json').is_file():
                integrity['continuation_errors'].append(str(actual))
        for name in continuation.get('interrupted_trajectories_restart_from_initial', []):
            if (Path(continuation['parent_run']) / name / 'summary.json').exists():
                integrity['continuation_errors'].append(name + ': restart completed trajectory')
    integrity['unique_resolved_trial_directories'] = len(set(resolved))
    integrity['origins'] = dict(origins)
    integrity['environment_error_causes'] = dict(collections.Counter(e['cause'] for e in envs))
    vi = ROOT / 'runs/evaluation-official-vietnamese-continuation-01'
    integrity['vietnamese'] = {'manifest_equal_frozen': read(vi / 'manifest.json') == read(FREEZE / 'vietnamese-manifest/manifest.json'),
        'completed_summaries': len(list(vi.glob('evaluation_*/summary.json'))), 'results_exists': (vi / 'results.json').exists(),
        'linked_completed': read(vi / 'continuation.json')['completed_trials_linked']}
    aggregates = []
    for method in manifest['methods']:
        for group in ['ALL', 'static', 'ospf', 'ebgp_prefix', 'path_regression']:
            t = [x for x in trials if x['method'] == method and (group == 'ALL' or x['task_group'] == group)]
            count = collections.Counter(x['status'] for x in t)
            n = len(t)
            scoreable = count['pass'] + count['fail']
            evaluations = sum(x['evaluations'] for x in t)
            calls = total_known(x['generation_calls'] for x in t)
            row = {'method': method, 'task_group': group, 'planned': n, 'attempted': n,
                **{s: count[s] for s in ('pass', 'fail', 'unsupported', 'environment_error')}, 'missing': 0,
                'ever_syntax_pass': sum(x['ever_syntax_pass'] for x in t), 'syntax_trial_denominator': n,
                'syntax_pass_evaluations': sum(x['syntax_pass_rounds'] for x in t), 'evaluation_denominator': evaluations,
                'verified_pass_rate': count['pass'] / n, 'scoreable': scoreable,
                'pass_per_scoreable': count['pass'] / scoreable if scoreable else None,
                'generation_calls': calls, 'repair_distribution': dict(collections.Counter(str(x['repair_count']) for x in t)),
                'first_errors': dict(collections.Counter(f"{x['first_error_tool']}:{x['first_error_property']}" for x in t)),
            }
            for field in ('input_tokens', 'output_tokens', 'llm_seconds', 'verifier_seconds', 'trial_total_seconds', 'solver_seconds'):
                known = [x[field] for x in t if isinstance(x[field], (int, float))]
                row[field] = {'sum_known': sum(known) if known else None, 'known_trials': len(known), 'denominator': n,
                    'median_known': statistics.median(known) if known else None}
            aggregates.append(row)
    common = [r for r in rows if r['task_group'] in ('static', 'path_regression')]
    comparisons = []
    for left, right, subset in [('A1', 'B1', rows), ('A2', 'B1', rows), ('A2', 'A1', rows), ('B1', 'B0', common), ('A1', 'B0', common), ('A2', 'B0', common)]:
        for group in ['ALL'] + sorted({r['task_group'] for r in subset}):
            selected = [r for r in subset if group == 'ALL' or r['task_group'] == group]
            try:
                comparison = paired_bootstrap(selected, left, right)
            except ValueError as exc:
                comparison = {'comparison': left + '-' + right, 'unavailable': str(exc)}
            comparisons.append({'task_group': group, 'planned_pairs': len(selected) // 4, **comparison})
    paired = []
    for case in manifest['cases']:
        item = {'case_id': case}
        for method in manifest['methods']:
            rs = sorted((x for x in trials if x['case_id'] == case and x['method'] == method), key=lambda x: x['repeat'])
            item[method] = json.dumps([{k: x[k] for k in ('repeat', 'status', 'repair_count', 'input_tokens', 'output_tokens', 'trial_total_seconds')} for x in rs])
        paired.append(item)
    restore = read(RUN / 'restore.json')
    triangle = Path(restore['restored'])
    six = ROOT / 'runs/sixrouter/evidence/20261112T174110-221667+0700-six-destroy'
    last = RUN / 'evaluation_path_regression_06-A2-2/round-0/record.json'
    iso = lambda p: datetime.datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat()
    provenance = {'last_record': rel(last), 'last_record_mtime': iso(last), 'restore_pointer': rel(RUN / 'restore.json'),
        'restore_pointer_mtime': iso(RUN / 'restore.json'), 'results_mtime': iso(RUN / 'results.json'), 'steps': []}
    for directory in (six, triangle):
        commands = [read(f) for f in sorted(directory.glob('*command.json'))]
        summary = read(directory / 'summary.json')
        assert summary['status'] == 'pass' and commands and all(c['returncode'] == 0 for c in commands)
        provenance['steps'].append({'directory': rel(directory), 'status': summary['status'], 'at': summary['at'],
            'command_count': len(commands), 'all_exit_zero': True, 'summary_sha256': sha(directory / 'summary.json'),
            'first_command_at': commands[0]['at'], 'last_command_at': commands[-1]['at']})
    save('restore-provenance.json', provenance)
    save('integrity.json', integrity)
    save('aggregates.json', aggregates)
    local = ROOT / 'runs/evaluation-structured-review-20261112-01'
    local.mkdir(exist_ok=True)
    (local / 'environment-errors-full.json').write_text(json.dumps(envs, ensure_ascii=False, indent=2) + '\n')
    compact = []
    for e in envs:
        compact.append({k: e[k] for k in ('trial', 'case_id', 'method', 'repeat', 'cause', 'record')} | {
            'environment_properties': [x['property'] for x in e['errors']],
            'evidence': sorted({rel(p) for x in e['errors'] for p in (x.get('evidence') or [])}),
            'disagreement_properties': [x['property_id'] for x in e['disagreements']],
            'coexisting_candidate_failure_count': len(e['coexisting_candidate_failures'])})
    save('environment-errors.json', compact)
    save('paired-bootstrap.json', comparisons)
    export_csv('trials.csv', trials)
    export_csv('case-comparison.csv', paired)
    export_csv('counts.csv', [{k: r[k] for k in ('method', 'task_group', 'planned', 'pass', 'fail', 'unsupported', 'environment_error', 'ever_syntax_pass', 'syntax_trial_denominator', 'syntax_pass_evaluations', 'evaluation_denominator', 'verified_pass_rate', 'scoreable', 'pass_per_scoreable')} for r in aggregates])
    print(json.dumps(integrity, ensure_ascii=False, indent=2))
    assert integrity['manifest_equal_frozen'] and integrity['git_index_equal_frozen']
    assert integrity['results_count'] == 288 and integrity['unique_resolved_trial_directories'] == 288
    for field in ('manifest_file_differences', 'frozen_file_differences', 'duplicate_keys', 'missing_keys', 'unexpected_keys', 'summary_mismatches', 'broken_trial_links', 'missing_records', 'missing_evidence', 'metric_mismatches', 'record_status_mismatches', 'continuation_errors'):
        assert not integrity[field], (field, integrity[field])
    print('ALL', json.dumps([r for r in aggregates if r['task_group'] == 'ALL'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
