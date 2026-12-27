"""Paired per-case comparison between arms of closed fresh-choice runs (read-only: no model, no lab, no re-grading).

An arm is a label plus one or more run directories (several runs = repeats pooled per case). A comparison is
`ARM:METHOD-ARM:METHOD`. Unit = case (pass fraction over its repeats); only cases present on both sides are paired and
unpaired cases are listed. Per task group: mean difference, bootstrap 95% CI (10,000 resamples of cases, seed 539),
better/equal/worse cases, exact two-sided sign test. `pooled_supplement` mixes task groups and is not the declared unit
of analysis. environment_error is never a pass; `excluding_E` is a sensitivity view that drops E trajectories (and
cases left empty) instead of counting them as not passed. `detour` = some required path is longer than the shortest
router path. `round0_input` tells whether paired cases sent byte-identical messages/options at round 0.
A method that was not run is absent, never zero. Runs that are unfinished or in flight are refused.

Usage: python3 scripts/compare_fresh_choice_arms.py --arm P2=runs/x --arm P1=runs/y+runs/z \
         --compare P2:A2-P1:A2 [--note text] --out results/new-file.json
"""
import argparse
import json
import random
from collections import defaultdict, deque
from pathlib import Path

from analyze_fresh_choice import SAMPLES, SEED, bootstrap, sign_p
from metrics_fresh_choice import summarize, trajectory_row

ROOT = Path(__file__).resolve().parents[1]
CASE_ROOTS = ('data/benchmark', 'data/extension', 'data/extension2')


def load_run(run):
    state = json.loads((Path(run) / 'state.json').read_text())
    trajectories = list(state['trajectories'].values())
    if state.get('inflight') or len(trajectories) != state['planned'] or not all(t.get('terminal') for t in trajectories):
        raise SystemExit(f'{run}: run is not closed ({len(trajectories)}/{state["planned"]}); refusing to analyze')
    return trajectories


def load_arm(runs):
    cells, group = defaultdict(list), {}
    for run in runs:
        for t in load_run(run):
            cells[t['case_id'], t['method']].append(dict(t, run=str(run)))
            group[t['case_id']] = t['task_group']
    return cells, group


def rate(trajectories, drop_e=False):
    kept = [t for t in trajectories if not (drop_e and t['status'] == 'environment_error')]
    return sum(t['status'] == 'pass' for t in kept) / len(kept) if kept else None


def paired(left, right, cases, drop_e=False):
    pairs = [(rate(left[c], drop_e), rate(right[c], drop_e)) for c in cases]
    diffs = [a - b for a, b in pairs if a is not None and b is not None]
    if not diffs:
        return None
    better, worse = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    return {'cases': len(diffs), 'mean_diff': sum(diffs) / len(diffs),
            'ci95': list(bootstrap(diffs, random.Random(SEED))), 'better': better,
            'equal': len(diffs) - better - worse, 'worse': worse, 'sign_test_p': sign_p(better, worse)}


def is_detour(public, topology):
    routers = {n['name'] for n in topology['nodes'] if n['kind'] == 'router'}
    links = defaultdict(set)
    for link in topology['links']:
        a, b = link['a']['node'], link['b']['node']
        if a in routers and b in routers:
            links[a].add(b)
            links[b].add(a)

    def shortest(a, b):
        seen, queue = {a: 0}, deque([a])
        while queue:
            x = queue.popleft()
            for y in links[x] - set(seen):
                seen[y] = seen[x] + 1
                queue.append(y)
        return seen[b]
    paths = [[n for n in t['required_path'] if n in routers] for t in public['specification']['traffic'] if t.get('required_path')]
    return any(len(p) - 1 > shortest(p[0], p[-1]) for p in paths if p)


def case_detour(case_id):
    for root in CASE_ROOTS:
        for path in sorted((ROOT / root).glob(f'**/{case_id}/public.json')):
            public = json.loads(path.read_text())
            return is_detour(public, json.loads((path.parent / public['topology']).resolve().read_text()))
    return None


def round0_inputs(trajectories):
    return {(r['messages_sha256'], r['options_sha256']) for t in trajectories for r in t['records'][:1] if r.get('messages_sha256')}


def analyze(arm_runs, comparisons):
    arms = {name: load_arm(runs) for name, runs in arm_runs.items()}
    group = {c: g for _, groups in arms.values() for c, g in groups.items()}
    detour = {c: case_detour(c) for c in group}
    out = {'unit': 'case (pass fraction over repeats)', 'seed': SEED, 'samples': SAMPLES,
           'arms': {n: [str(r) for r in runs] for n, runs in arm_runs.items()}, 'counts': {}, 'comparisons': {}, 'cases': {}}
    for name, (cells, _) in arms.items():
        rows = defaultdict(list)
        for (c, m), ts in cells.items():
            rows[f'{group[c]} {m}'] += ts
            out['cases'].setdefault(c, {'group': group[c], 'detour': detour[c]})[f'{name}:{m}'] = {
                'pass': sum(t['status'] == 'pass' for t in ts), 'E': sum(t['status'] == 'environment_error' for t in ts), 'n': len(ts),
                'terminal': [t['terminal'] for t in ts], 'repairs': [max(0, len(t['records']) - 1) for t in ts],
                'round0_distinct_candidates': len({t['records'][0].get('candidate_sha256') for t in ts if t['records']})}
        out['counts'][name] = {k: summarize([trajectory_row(t) for t in ts]) for k, ts in sorted(rows.items())}
    for spec in comparisons:
        (la, lm), (ra, rm) = (side.split(':') for side in spec.split('-'))
        left = {c: ts for (c, m), ts in arms[la][0].items() if m == lm}
        right = {c: ts for (c, m), ts in arms[ra][0].items() if m == rm}
        if not left or not right:
            raise SystemExit(f'{spec}: a side was never run')
        both = sorted(set(left) & set(right))
        scopes = {g: [c for c in both if group[c] == g] for g in sorted({group[c] for c in both})}
        if len(scopes) > 1:
            scopes['pooled_supplement'] = both
        scopes['detour_only_supplement'] = [c for c in both if detour[c]]
        same = [c for c in both if round0_inputs(left[c]) == round0_inputs(right[c])]
        out['comparisons'][spec] = {
            'round0_input': {'identical_cases': len(same), 'different_cases': sorted(set(both) - set(same))},
            'unpaired_cases': sorted(set(left) ^ set(right)),
            'scopes': {s: dict(paired(left, right, ids), excluding_E=paired(left, right, ids, True)) for s, ids in scopes.items() if ids}}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--arm', action='append', required=True)
    ap.add_argument('--compare', action='append', required=True)
    ap.add_argument('--note', action='append', default=[])
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f'{a.out} exists; results are never overwritten')
    arms = {name: [Path(r) for r in runs.split('+')] for name, runs in (x.split('=', 1) for x in a.arm)}
    result = dict({'notes': a.note}, **analyze(arms, a.compare))
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    for spec, v in result['comparisons'].items():
        print(spec, 'same round-0 input', v['round0_input']['identical_cases'])
        for s, r in v['scopes'].items():
            e = r['excluding_E']
            print(f"  {s}: n={r['cases']} {r['mean_diff']:+.3f} CI[{r['ci95'][0]:.3f};{r['ci95'][1]:.3f}] "
                  f"{r['better']}/{r['equal']}/{r['worse']} p={r['sign_test_p']:.3f}" + (f" | no-E n={e['cases']} {e['mean_diff']:+.3f}" if e else ''))


if __name__ == '__main__':
    main()
