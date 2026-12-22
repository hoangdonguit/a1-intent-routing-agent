"""Paired per-case statistics for a fresh-choice run (read-only, no model, no lab).

Unit = case: per-method pass fraction over its repeats (repeats are not independent at temperature 0). Per task group:
bootstrap 95% CI (10,000 resamples of cases, seed 539, methods of the same case resampled together) of the paired
difference A1-B1, A2-B1, A2-A1; better/equal/worse case counts and a two-sided exact sign test over non-tied cases;
repair success among cases B1 failed; environment_error counts shown as denominators (E is never a pass).
"""
import argparse
import json
import random
from collections import defaultdict
from math import comb
from pathlib import Path

PAIRS = (('A1', 'B1'), ('A2', 'B1'), ('A2', 'A1'))
SEED, SAMPLES = 539, 10000


def sign_p(better, worse):
    n = better + worse
    if n == 0:
        return 1.0
    k = min(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def bootstrap(diffs, rng):
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(SAMPLES))
    return means[int(0.025 * SAMPLES)], means[int(0.975 * SAMPLES) - 1]


def load(run):
    state = json.loads((Path(run) / 'state.json').read_text())
    cases = defaultdict(lambda: defaultdict(list))
    group = {}
    for t in state['trajectories'].values():
        if t.get('terminal'):
            cases[t['case_id']][t['method']].append(t)
            group[t['case_id']] = t['task_group']
    return cases, group


def analyze(run):
    cases, group = load(run)
    rng = random.Random(SEED)
    out = {}
    for g in sorted(set(group.values())):
        ids = sorted(c for c in cases if group[c] == g)
        rate = {c: {m: sum(t['status'] == 'pass' for t in cases[c][m]) / len(cases[c][m]) for m in cases[c] if cases[c][m]} for c in ids}
        rows = {'cases': len(ids), 'trajectories': {m: sum(len(cases[c][m]) for c in ids) for m in ('B1', 'A1', 'A2')},
                'environment_errors': {m: sum(t['status'] == 'environment_error' for c in ids for t in cases[c][m]) for m in ('B1', 'A1', 'A2')},
                'pass_rate': {m: sum(rate[c].get(m, 0) for c in ids) / len(ids) for m in ('B1', 'A1', 'A2')}, 'pairs': {}}
        for a, b in PAIRS:
            diffs = [rate[c].get(a, 0) - rate[c].get(b, 0) for c in ids]
            better, worse = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
            lo, hi = bootstrap(diffs, rng)
            rows['pairs'][f'{a}-{b}'] = {'mean_diff': sum(diffs) / len(diffs), 'ci95': [lo, hi], 'better': better, 'equal': len(diffs) - better - worse,
                                          'worse': worse, 'sign_test_p': sign_p(better, worse)}
        failed = [c for c in ids if rate[c].get('B1', 0) < 1]
        rows['repair_success_among_B1_fail_cases'] = {m: {'cases': len(failed), 'mean_pass': (sum(rate[c].get(m, 0) for c in failed) / len(failed)) if failed else None}
                                                      for m in ('A1', 'A2')}
        rows['repaired_pass_trajectories'] = {m: sum(1 for c in ids for t in cases[c][m] if t['status'] == 'pass' and len(t['records']) > 1) for m in ('A1', 'A2')}
        out[g] = rows
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = {'run': str(args.run), 'seed': SEED, 'samples': SAMPLES, 'unit': 'case (pass fraction over repeats)', 'groups': analyze(args.run)}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
