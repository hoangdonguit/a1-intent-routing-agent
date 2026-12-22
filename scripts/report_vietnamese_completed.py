"""Offline report from saved terminal summaries; never calls models or lab tools."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import random
import statistics


def read(path):
    return json.loads(Path(path).read_text())


def counts(rows):
    c = collections.Counter(r['status'] for r in rows)
    return {k: c[k] for k in ('pass', 'fail', 'environment_error')}


def percentile(values, p):
    values = sorted(values)
    pos = (len(values) - 1) * p
    i = int(pos)
    return values[i] + (values[min(i + 1, len(values) - 1)] - values[i]) * (pos - i)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    manifest = read(args.run / 'manifest.json')
    rows = read(args.run / 'results.json')
    expected = {(c, m, n) for c in manifest['cases'] for m in manifest['methods']
                for n in range(manifest['repeats'])}
    identities = [(r['case_id'], r['method'], r['repeat']) for r in rows]
    assert len(identities) == len(set(identities)) and set(identities) == expected
    restore_path = Path(read(args.run / 'restore.json')['restored']) / 'summary.json'
    assert read(restore_path)['status'] == 'pass'
    output = []
    round_stats = collections.Counter()
    failure_groups = collections.defaultdict(collections.Counter)
    error_details = []
    inputs = {args.run / 'manifest.json', args.run / 'results.json', args.run / 'restore.json'}
    inputs.add(restore_path)
    for row in rows:
        local_summary = args.run / ('%s-%s-%s' % (row['case_id'], row['method'], row['repeat'])) / 'summary.json'
        assert read(local_summary) == row, str(local_summary)
        inputs.add(local_summary)
        records, contents = [], []
        for record_path in row['rounds']:
            path = Path(record_path)
            inputs.add(path)
            record = read(path)
            records.append(record)
            round_stats['records'] += 1
            round_stats['generation_called'] += bool(record.get('generation_called'))
            round_stats['context_blocked'] += record.get('context_preflight', {}).get('within_budget') is False
            round_stats['context_8192_within_budget'] += (record.get('actual_context_length') == 8192
                and record.get('context_preflight', {}).get('within_budget') is True)
            raw = path.parent / 'raw-response.json'
            if raw.exists():
                inputs.add(raw)
                response = read(raw)
                round_stats['raw_responses'] += 1
                round_stats['length_stops'] += response.get('done_reason') == 'length'
                contents.append(response.get('message', {}).get('content'))
        final = records[-1]['evaluation']
        tools = {r['tool']: r for r in final.get('reports', [])}
        syntax = tools.get('syntax_checker', {}).get('status')
        errors = final.get('errors', [])
        if row['status'] == 'environment_error':
            category = 'environment_reset'
        elif any(e.get('tool') == 'output_parser' for e in errors):
            category = 'output_policy_or_contract'
        elif syntax == 'fail':
            category = 'frr_syntax_or_load'
        elif row['status'] == 'fail':
            category = 'routing_or_path'
            assert tools.get('lab_ping_tester', {}).get('status') == 'fail'
            assert tools.get('batfish_verifier', {}).get('status') == 'fail'
        else:
            category = 'pass'
            assert syntax == 'pass'
            assert tools.get('lab_ping_tester', {}).get('status') == 'pass'
            assert tools.get('batfish_verifier', {}).get('status') == 'pass'
        failure_groups[row['task_group']][category] += 1
        first = records[0]['evaluation']['status']
        repeated = len(contents) > 1 and len(set(contents[1:])) == 1
        tool_status = {k: v.get('status') for k, v in tools.items()}
        item = {k: row[k] for k in ('case_id', 'task_group', 'method', 'repeat', 'status',
                                     'generation_calls', 'repair_count', 'stop_reason')}
        item.update(category=category, first_status=first, final_syntax=syntax,
                    repair_outputs_identical=repeated, final_record=row['rounds'][-1],
                    terminal_tool_status=tool_status,
                    final_error_properties=sorted({e.get('property', '') for e in errors}),
                    cumulative=row['cumulative'], trial_total_seconds=row.get('trial_total_seconds'),
                    milestones=row['milestones'])
        output.append(item)
        if row['status'] == 'environment_error':
            path = Path(row['rounds'][-1]).parent / 'evaluation/reset/reset-isolation.json'
            inputs.add(path)
            reset = read(path)
            error_details.append(dict(case_id=row['case_id'], method=row['method'], repeat=row['repeat'],
                                      evidence=str(path),
                                      fresh_container_ids=reset['fresh_container_ids'],
                                      source_files_unchanged=reset['source_files_unchanged'],
                                      other_containers_unchanged=reset['before']['other'] == reset['after']['other'],
                                      networks_unchanged=reset['before']['networks'] == reset['after']['networks'],
                                      routes_before=reset['before']['routes'], routes_after=reset['after']['routes']))
    methods = {}
    for method in manifest['methods']:
        subset = [r for r in output if r['method'] == method]
        fields = ('input_tokens', 'output_tokens', 'llm_seconds', 'verifier_seconds', 'total_seconds')
        totals = {k: (sum(r['cumulative'][k] for r in subset)
                      if all(r['cumulative'].get(k) is not None for r in subset) else None) for k in fields}
        methods[method] = dict(counts=counts(subset), total=len(subset),
            syntax_pass=sum(r['final_syntax'] == 'pass' for r in subset),
            initial_syntax_pass=sum(next((t['status'] for t in read(r['rounds'][0])['evaluation'].get('reports', [])
                                         if t['tool'] == 'syntax_checker'), None) == 'pass'
                                    for r in rows if r['method'] == method),
            generation_calls=sum(r['generation_calls'] for r in subset),
            mean_repairs=statistics.mean(r['repair_count'] for r in subset),
            mean_repairs_pass=statistics.mean(r['repair_count'] for r in subset if r['status'] == 'pass'),
            fail_to_pass=sum(r['first_status'] == 'fail' and r['status'] == 'pass' for r in subset),
            first_fail=sum(r['first_status'] == 'fail' for r in subset),
            repeated_repair_outputs=sum(r['repair_outputs_identical'] for r in subset),
            cumulative_totals=totals,
            mean_trial_seconds=statistics.mean(r['trial_total_seconds'] for r in subset),
            milestones={str(n): dict(collections.Counter(r['milestones'][str(n)] for r in subset))
                        for n in (1, 3, 5)})
    # A case is the bootstrap unit; preserve all repeats and methods within each draw.
    grouped = {g: sorted({r['case_id'] for r in rows if r['task_group'] == g})
               for g in sorted({r['task_group'] for r in rows})}
    by_case = {c: {m: sum(r['status'] == 'pass' for r in rows
                         if r['case_id'] == c and r['method'] == m) / manifest['repeats']
                   for m in manifest['methods']} for c in manifest['cases']}
    rng = random.Random(539)
    comparisons = [('A1', 'B1'), ('A2', 'B1'), ('A2', 'A1')]
    boot = {pair: [] for pair in comparisons}
    group_boot = {g: {pair: [] for pair in comparisons} for g in grouped}
    for _ in range(10000):
        sampled = {g: rng.choices(cases, k=len(cases)) for g, cases in grouped.items()}
        all_cases = [c for cases in sampled.values() for c in cases]
        for a, b in comparisons:
            boot[(a, b)].append(statistics.mean(by_case[c][a] - by_case[c][b] for c in all_cases))
            for g, cases in sampled.items():
                group_boot[g][(a, b)].append(statistics.mean(by_case[c][a] - by_case[c][b] for c in cases))
    def compare(cases, samples):
        result = {}
        for a, b in comparisons:
            deltas = [by_case[c][a] - by_case[c][b] for c in cases]
            result[f'{a}-{b}'] = dict(delta_pp=100 * statistics.mean(deltas),
                ci95_pp=[100 * percentile(samples[(a, b)], x) for x in (.025, .975)],
                better_cases=sum(x > 0 for x in deltas), tied_cases=sum(x == 0 for x in deltas),
                worse_cases=sum(x < 0 for x in deltas))
        return result
    result = dict(run=str(args.run), identity_check=f'{len(expected)} unique expected identities and local summaries agree',
        restore_evidence=str(restore_path), restore_status='pass',
        counts=counts(rows), methods=methods, groups={g: counts([r for r in rows if r['task_group'] == g]) for g in grouped},
        terminal_categories={g: dict(v) for g, v in failure_groups.items()}, round_stats=dict(round_stats),
        environment_errors=error_details,
        bootstrap=dict(seed=539, samples=10000, unit='case stratified by task group; all repeats and methods retained',
                       environment_error_policy='not pass; retained in fixed denominator, never relabeled fail',
                       overall=compare(manifest['cases'], boot),
                       groups={g: compare(cases, group_boot[g]) for g, cases in grouped.items()}),
        source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inputs)})
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    with (args.out / 'trials.csv').open('w', newline='') as stream:
        keys = ['case_id', 'task_group', 'method', 'repeat', 'status', 'category', 'first_status',
                'final_syntax', 'generation_calls', 'repair_count', 'stop_reason',
                'repair_outputs_identical', 'trial_total_seconds', 'final_record']
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(output)
    print(json.dumps({k: v for k, v in result.items() if k not in ('source_sha256', 'environment_errors')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
