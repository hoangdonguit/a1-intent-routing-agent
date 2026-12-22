"""Paired comparison P2-holdout vs P1-holdout on the 12 ext_holdout cases (read-only, no model, no lab).

Declared in docs/GIAO_THUC_PHU_LUC_1.md: unit = case (pass fraction over 3 repeats), per task group bootstrap 95% CI
(10,000 resamples of cases, seed 539) and exact two-sided sign test. Pooled 12-case figures are reported as a
supplement. Also lists per case: detour flag, per-method pass counts, pass rounds, and whether any OSPF candidate
contains `ip ospf cost`. E is never a pass.
Usage: python3 scripts/compare_holdout_p2_p1.py <p1_run> <p2_run> [--out file.json]
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from analyze_fresh_choice import bootstrap, sign_p, SEED

METHODS = ('B1', 'A1', 'A2')
SPLIT = Path(__file__).resolve().parents[1] / 'data/extension/split-v1.json'


def load(run):
    state = json.loads((Path(run) / 'state.json').read_text())
    out = defaultdict(lambda: defaultdict(list))
    for t in state['trajectories'].values():
        if t.get('terminal'):
            out[t['case_id']][t['method']].append(t)
    return out


def uses_ospf_cost(t):
    for r in t['records']:
        p = Path(r['directory']) / 'raw-response.json'
        if p.exists() and 'ospf cost' in p.read_text(errors='ignore'):
            return True
    return False


def cost(ts):
    tin = [r['metrics'].get('input_tokens') for t in ts for r in t['records'] if r.get('metrics')]
    tout = [r['metrics'].get('output_tokens') for t in ts for r in t['records'] if r.get('metrics')]
    sec = [sum(r.get('elapsed_seconds') or 0 for r in t['records']) for t in ts]
    n = len(ts)
    return {'input_tokens_per_traj': sum(x for x in tin if x) / n, 'output_tokens_per_traj': sum(x for x in tout if x) / n,
            'elapsed_seconds_per_traj': sum(sec) / n, 'unmeasured_token_calls': sum(x is None for x in tin)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('p1', type=Path)
    ap.add_argument('p2', type=Path)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    split = json.loads(SPLIT.read_text())['groups']
    group_of = {c: g for g, v in split.items() for c in v['ext_holdout']}
    detour = {c: v['detour'][c] for g, v in split.items() for c in v['ext_holdout']}
    runs = {'P1': load(a.p1), 'P2': load(a.p2)}
    rate = {r: {c: {m: sum(t['status'] == 'pass' for t in runs[r][c][m]) / len(runs[r][c][m]) for m in METHODS} for c in group_of} for r in runs}
    rng = random.Random(SEED)
    res = {'p1': str(a.p1), 'p2': str(a.p2), 'unit': 'case', 'groups': {}, 'cases': {}, 'cost': {}}
    for scope in sorted(set(group_of.values())) + ['all_12_cases_supplement']:
        ids = sorted(c for c in group_of if scope.startswith('all') or group_of[c] == scope)
        rows = {}
        comps = [(f'P2-P1 {m}', [rate['P2'][c][m] - rate['P1'][c][m] for c in ids]) for m in METHODS]
        comps += [(f'P2 {x}-{y}', [rate['P2'][c][x] - rate['P2'][c][y] for c in ids]) for x, y in (('A2', 'B1'), ('A2', 'A1'), ('A1', 'B1'))]
        for name, d in comps:
            b, w = sum(x > 0 for x in d), sum(x < 0 for x in d)
            rows[name] = {'mean_diff': sum(d) / len(d), 'ci95': list(bootstrap(d, rng)), 'better': b, 'equal': len(d) - b - w,
                          'worse': w, 'sign_test_p': sign_p(b, w)}
        res['groups'][scope] = {'cases': len(ids), 'comparisons': rows}
    for c in sorted(group_of):
        row = {'group': group_of[c], 'detour': detour[c]}
        for r in runs:
            for m in METHODS:
                ts = sorted(runs[r][c][m], key=lambda t: t['repeat'])
                row[f'{r} {m}'] = {'pass': sum(t['status'] == 'pass' for t in ts), 'E': sum(t['status'] == 'environment_error' for t in ts),
                                   'n': len(ts), 'pass_rounds': [len(t['records']) - 1 for t in ts if t['status'] == 'pass']}
                if group_of[c] == 'ospf':
                    row[f'{r} {m}']['any_ip_ospf_cost'] = any(uses_ospf_cost(t) for t in ts)
        res['cases'][c] = row
    for r in runs:
        for m in METHODS:
            res['cost'][f'{r} {m}'] = cost([t for c in group_of for t in runs[r][c][m]])
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if a.out:
        a.out.write_text(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
