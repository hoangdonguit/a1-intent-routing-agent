"""Offline preparation of fresh-choice v10: eBGP dev cases, 14B, hint level L0 (payloads equal v11); A2 findings add peer_link_check (bgp_peer_feedback) (no router_links, original eBGP prompt, frr-system-v1 for path).

No model call, no lab deploy. Hint ladder: L0 (this) < L1 (v9: + router_links) < L2 (v10: + FRR binding sentence). v10 passed 18/18 at L2, so B1/A1/A2
cannot be told apart there; L0 measures what one-pass and the agents do without those aids. Dev only.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v9 as p9

VERSION = 'fresh-choice-atomic-prepost-v12'
OUT = ROOT / 'runs/fresh-choice-dev-v12-prep-20261211-01'
BGP_TREATMENT = 'bgp-fresh-host-source-v2'  # level L0: no router_links, no FRR-binding sentence
GROUPS = ('ebgp_prefix',)
MODEL, DIGEST, CHANGED_GROUPS = p9.MODEL, p9.DIGEST, p9.CHANGED_GROUPS
V9_FILES = p9.my_files  # captured before patching


def my_files():
    files = V9_FILES()
    for p in (Path(__file__), ROOT / 'ops/run_fresh_choice_dev_v12.py', ROOT / 'ops/run_fresh_choice_dev_v12.sh',
              ROOT / 'ops/prepare_fresh_choice_dev_v9.py', ROOT / 'ops/run_fresh_choice_dev_v9.py',
              ROOT / 'prompts/bgp-fresh-host-source-v2.txt', ROOT / 'ops/prepare_fresh_choice_dev_v10.py', ROOT / 'ops/prepare_fresh_choice_dev_v11.py', ROOT / 'src/a1_intent_routing/bgp_peer_feedback.py'):
        files[str(p.resolve())] = p2.sha(p)
    return files


def _patched(fn, out):
    names = ('VERSION', 'OUT', 'BGP_TREATMENT', 'BGP', 'my_files', 'ADJACENCY_GROUPS', 'FRR')
    saved = {n: getattr(p9, n) for n in names}
    entries = p2.dev_entries
    p9.VERSION, p9.OUT, p9.BGP_TREATMENT = VERSION, OUT, BGP_TREATMENT
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    p9.my_files = my_files
    p9.ADJACENCY_GROUPS = ()
    p9.FRR = {a: {**p9.FRR[a], 'path_regression': 'frr-system-v1'} for a in p9.FRR}
    p2.dev_entries = lambda *a, **k: [e for e in entries(*a, **k) if e['task_group'] in GROUPS]
    try:
        return fn(out)
    finally:
        for n, v in saved.items():
            setattr(p9, n, v)
        p2.dev_entries = entries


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
