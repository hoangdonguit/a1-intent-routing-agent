"""Offline preparation of fresh-choice v13b: model ladder rung 4B, all eight dev cases, hint level L2 (frozen candidate).

No model call, no lab deploy. Same pipeline as v9/v10 (router_links for path+eBGP, v4 A2 next-hop feedback, atomic repair prompt v2,
eBGP prompt bgp-fresh-host-source-v5) with only the model changed: qwen3:4b-instruct-2507-q4_K_M. Dev only. Rung of the M3 ladder (14B = v9/v10).
Family note: Qwen2.5 (7B, 14B) vs Qwen3 (4B) differ in family, not only size; report it. Token budgets use the pinned Qwen2.5 tokenizer.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v9 as p9

VERSION = 'fresh-choice-atomic-prepost-v13b'
OUT = ROOT / 'runs/fresh-choice-dev-v13b-prep-20261212-01'
BGP_TREATMENT = 'bgp-fresh-host-source-v5'
GROUPS = ('static', 'ospf', 'ebgp_prefix', 'path_regression')
MODEL = 'qwen3:4b-instruct-2507-q4_K_M'
DIGEST = '0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0'  # /api/tags 2026-12-11
CHANGED_GROUPS = p9.CHANGED_GROUPS
V9_FILES = p9.my_files  # captured before patching


def my_files():
    files = V9_FILES()
    for p in (Path(__file__), ROOT / 'ops/run_fresh_choice_dev_v13b.py', ROOT / 'ops/run_fresh_choice_dev_v13b.sh',
              ROOT / 'ops/prepare_fresh_choice_dev_v9.py', ROOT / 'ops/run_fresh_choice_dev_v9.py',
              ROOT / 'prompts/bgp-fresh-host-source-v5.txt'):
        files[str(p.resolve())] = p2.sha(p)
    return files


def _patched(fn, out):
    names = ('VERSION', 'OUT', 'BGP_TREATMENT', 'BGP', 'my_files', 'MODEL', 'DIGEST')
    saved = {n: getattr(p9, n) for n in names}
    p9.VERSION, p9.OUT, p9.BGP_TREATMENT, p9.MODEL, p9.DIGEST = VERSION, OUT, BGP_TREATMENT, MODEL, DIGEST
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    p9.my_files = my_files
    try:
        return fn(out)
    finally:
        for n, v in saved.items():
            setattr(p9, n, v)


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
