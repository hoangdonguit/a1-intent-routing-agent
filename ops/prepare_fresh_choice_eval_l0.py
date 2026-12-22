"""Offline preparation of fresh-choice eval_l0: evaluation split, static/OSPF/path, 14B, hint level L0. No model call, no lab.

Pipeline = L0 pipeline (static v1; OSPF v5 interface-order; path frr-system-v1, no router_links). eBGP evaluation cases are not covered (see ops/eval_common.py). Run once per matrix row after the
evaluation protocol is locked; preparation itself reads only public.json/base of the 18 cases.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import eval_common as ec
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v9 as p9

VERSION = 'fresh-choice-atomic-prepost-eval_l0'
OUT = ROOT / 'runs/fresh-choice-eval_l0-prep-20261212-01'
BGP_TREATMENT = 'bgp-fresh-host-source-v5'
GROUPS = ec.GROUPS
MODEL, DIGEST, CHANGED_GROUPS = p9.MODEL, p9.DIGEST, p9.CHANGED_GROUPS
V9_FILES = p9.my_files


def my_files():
    files = V9_FILES()
    for p in (Path(__file__), ROOT / 'ops/run_fresh_choice_eval_l0.py', ROOT / 'ops/run_fresh_choice_eval_l0.sh', ROOT / 'ops/eval_common.py',
              ROOT / 'ops/prepare_fresh_choice_dev_v9.py', ROOT / 'ops/run_fresh_choice_dev_v9.py'):
        files[str(p.resolve())] = p2.sha(p)
    return files


def _patched(fn, out):
    names = ('VERSION', 'OUT', 'BGP_TREATMENT', 'BGP', 'my_files', 'ADJACENCY_GROUPS', 'FRR', 'load_public')
    saved = {n: getattr(p9, n) for n in names}
    saved_p2 = (p2.load_public, p2.model_request, p2.dev_entries)
    p9.VERSION, p9.OUT, p9.BGP_TREATMENT = VERSION, OUT, BGP_TREATMENT
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    p9.my_files = my_files
    p9.ADJACENCY_GROUPS = ()
    p9.FRR = {a: {**p9.FRR[a], 'path_regression': 'frr-system-v1'} for a in p9.FRR}
    p9.load_public = ec.load_public
    p2.load_public, p2.model_request, p2.dev_entries = ec.load_public, ec.model_request, ec.eval_entries
    try:
        return fn(out)
    finally:
        for n, v in saved.items():
            setattr(p9, n, v)
        p2.load_public, p2.model_request, p2.dev_entries = saved_p2


def request(cid, group, arm):
    return _patched(lambda _: p9.request(cid, group, arm), None)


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
