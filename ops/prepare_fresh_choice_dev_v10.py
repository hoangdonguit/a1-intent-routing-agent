"""Offline preparation of fresh-choice v10: eBGP dev cases only, 14B, v9 plus one public FRR fact in the eBGP prompt.

No model call, no lab deploy. v9 diagnosis (dev only): eBGP sessions are Established with correct remote ASNs, but peers
receive 0 prefixes because many peers have no import/export binding (FRR ebgp-requires-policy). `bgp-fresh-host-source-v5`
= v4 + one sentence stating that fact. Everything else equals v9. Reuses v9 preparation with patched constants.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v9 as p9

VERSION = 'fresh-choice-atomic-prepost-v10'
OUT = ROOT / 'runs/fresh-choice-dev-v10-prep-20261211-01'
BGP_TREATMENT = 'bgp-fresh-host-source-v5'
GROUP = 'ebgp_prefix'
MODEL, DIGEST, CHANGED_GROUPS = p9.MODEL, p9.DIGEST, p9.CHANGED_GROUPS
V9_FILES = p9.my_files  # captured before patching


def my_files():
    files = V9_FILES()
    for p in (Path(__file__), ROOT / 'ops/run_fresh_choice_dev_v10.py', ROOT / 'ops/run_fresh_choice_dev_v10.sh',
              ROOT / 'ops/prepare_fresh_choice_dev_v9.py', ROOT / 'ops/run_fresh_choice_dev_v9.py',
              ROOT / 'prompts/bgp-fresh-host-source-v5.txt'):
        files[str(p.resolve())] = p2.sha(p)
    return files


def _patched(fn, out):
    names = ('VERSION', 'OUT', 'BGP_TREATMENT', 'BGP', 'my_files')
    saved = {n: getattr(p9, n) for n in names}
    entries = p2.dev_entries
    p9.VERSION, p9.OUT, p9.BGP_TREATMENT = VERSION, OUT, BGP_TREATMENT
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    p9.my_files = my_files
    p2.dev_entries = lambda *a, **k: [e for e in entries(*a, **k) if e['task_group'] == GROUP]
    try:
        return fn(out)
    finally:
        for n, v in saved.items():
            setattr(p9, n, v)
        p2.dev_entries = entries


def request(cid, group, arm):
    saved = p9.BGP
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    try:
        return p9.request(cid, group, arm)
    finally:
        p9.BGP = saved


def prepare(out):
    return _patched(p9.prepare, out)


def check(out):
    return _patched(p9.check, out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    (prepare if args.action == 'prepare' else check)(args.out.resolve())
