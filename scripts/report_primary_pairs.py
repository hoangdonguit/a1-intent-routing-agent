"""Verified-success case bootstrap: all 3 repeats retained, env disclosed, no regrade."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import statistics


def compare(rows, left, right, samples=10000):
    selected = [r for r in rows if r['method'] in (left, right)]
    grouped = {}
    seen = set()
    for r in selected:
        key = r['case_id'], r['method'], r['repeat']
        if key in seen:
            raise ValueError('Duplicate trial')
        seen.add(key)
        grouped.setdefault(r['task_group'], {}).setdefault(r['case_id'], {}).setdefault(r['method'], {})[r['repeat']] = r['status']
    clusters, case_values = {}, {}
    for group, cases in grouped.items():
        clusters[group] = []
        for cid, methods in cases.items():
            if set(methods) != {left, right} or any(set(methods[m]) != {0, 1, 2} for m in (left, right)):
                raise ValueError('Missing paired method/repeat: '+cid)
            delta = statistics.mean(int(methods[left][n] == 'pass') - int(methods[right][n] == 'pass') for n in (0, 1, 2))
            clusters[group].append(delta)
            case_values[cid] = delta
    if not case_values:
        raise ValueError('No paired cases')
    rng = random.Random(539)
    draws = sorted(statistics.mean(rng.choice(values) for values in clusters.values() for _ in values) for _ in range(samples))
    return {'comparison': left+'-'+right, 'estimand': 'verified success, fixed denominator; env is not verified success, NOT relabeled routing failure',
            'mean_difference': statistics.mean(case_values.values()),
            'ci95': [draws[int(.025*(samples-1))], draws[int(.975*(samples-1))]],
            'samples': samples, 'seed': 539, 'bootstrap_unit': 'case within task group, all 3 repeats and methods retained',
            'paired_cases': len(case_values), 'paired_trials': len(case_values)*3,
            'status_by_method': {m: dict(Counter(r['status'] for r in selected if r['method'] == m)) for m in (left, right)},
            'case_better_equal_worse': [sum(x > 0 for x in case_values.values()), sum(x == 0 for x in case_values.values()), sum(x < 0 for x in case_values.values())]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    path = args.run/'results.json'
    rows = json.loads(path.read_text())
    assert len({r['input_mode'] for r in rows}) == 1
    pairs = [('A1', 'B1'), ('A2', 'B1'), ('A2', 'A1')]
    if any(r['method'] == 'B0' for r in rows):
        pairs += [(m, 'B0') for m in ('B1', 'A1', 'A2')]
    results = []
    for left, right in pairs:
        # B0 coverage was frozen BEFORE evaluation, not selected by success.
        subset = [r for r in rows if right != 'B0' or r['task_group'] in ('static', 'path_regression')]
        for group in ['all', *sorted({r['task_group'] for r in subset})]:
            block = subset if group == 'all' else [r for r in subset if r['task_group'] == group]
            results.append(dict(compare(block, left, right), task_group=group,
                                scope=('predeclared SyNET static/path; ' if right == 'B0' else '')
                                      +str(len({r['case_id'] for r in block}))+' cases'))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as f:
        json.dump({'version': 'fixed-denominator-case-cluster-v1', 'input_mode': rows[0]['input_mode'],
                   'source': str(path.resolve()), 'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                   'note': 'Supplement; old scoreable-sensitivity reports and primary statuses unchanged', 'records': results}, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
