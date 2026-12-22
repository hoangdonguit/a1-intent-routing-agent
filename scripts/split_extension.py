"""Split the M6 extension cases (static/OSPF/path) into ext-dev and ext-holdout. Offline, deterministic.

Why: the 24 evaluation cases were already seen (eval L1/L0), and the 8 original dev cases contain no forced-transit
(detour) requirement while 15/18 evaluation cases do (docs/CHAN_DOAN_EVAL_L1.md §3). A new development set and a new,
never-run holdout are taken from data/extension. Stratified per task group by whether a case has a detour flow
(a required path with 3 routers on triangle3), shuffled with seed 539, half to dev and half to holdout.
The rule is written before any model sees these cases. eBGP extension cases are left out (no eBGP runner beyond dev).
Output: data/extension/split-v1.json
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'data/extension'
OUT = EXT / 'split-v1.json'
SEED = 539
GROUPS = ('static', 'ospf', 'path_regression')


def has_detour(public):
    return any(sum(1 for n in t.get('required_path') or [] if n.startswith('R')) >= 3
               for t in public['specification'].get('traffic', []))


def split():
    entries = json.loads((EXT / 'manifest.json').read_text())['entries']
    rng = random.Random(SEED)
    out = {'seed': SEED, 'rule': __doc__.strip().splitlines()[0], 'groups': {}}
    for group in GROUPS:
        cases = sorted(e['case_id'] for e in entries if e['task_group'] == group)
        strata = {True: [], False: []}
        for cid in cases:
            strata[has_detour(json.loads((EXT / cid / 'public.json').read_text()))].append(cid)
        dev, hold = [], []
        for key in (True, False):
            pool = sorted(strata[key])
            rng.shuffle(pool)
            half = len(pool) // 2
            # odd stratum: the extra case goes to holdout, so holdout is never easier on detours than dev
            dev += pool[:half]
            hold += pool[half:]
        while len(dev) < len(hold) - 1:
            dev.append(hold.pop())  # keep 4/4 when strata are odd on both sides
        out['groups'][group] = {'ext_dev': sorted(dev), 'ext_holdout': sorted(hold),
                                'detour': {c: c in strata[True] for c in cases}}
    return out


def main():
    value = split()
    OUT.write_text(json.dumps(value, indent=2) + '\n')
    for g, v in value['groups'].items():
        print(g, 'dev', v['ext_dev'], 'holdout', v['ext_holdout'],
              'detour dev/holdout', sum(v['detour'][c] for c in v['ext_dev']), sum(v['detour'][c] for c in v['ext_holdout']))


if __name__ == '__main__':
    main()
