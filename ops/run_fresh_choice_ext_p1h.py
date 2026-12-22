"""Row P1-holdout (docs/GIAO_THUC_PHU_LUC_1.md): the eval-L1 pipeline on ext_holdout (12 cases, 3 repeats), 14B, ECMP v2.

Control for P2-holdout. Pipeline = eval L1 (static frr-system-v1, OSPF v5, path v7 + router_links, eBGP n/a; A2 v4 findings).
Reuses ops/ext_v14.py wiring with the P2 prompt map, router_links groups and A2 extra findings replaced at runtime.
Actions: prepare-offline | check-offline | prepare/check/freeze-ext/run/resume/stop/status/recover."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

ext_v14.FRR_V14 = {'static': None, 'ospf': 'frr-system-v5-interface-order', 'path_regression': 'frr-system-v7-adjacency'}
ext_v14.ADJACENCY = ('path_regression', 'ebgp_prefix')
_fix = ext_v14._fix_manifest


def _fix_p1(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and 'pipeline_p2' in value:
        value = dict(value)
        p = value.pop('pipeline_p2')
        p.update(frr_prompts=ext_v14.FRR_V14, router_links_groups=list(ext_v14.ADJACENCY),
                 a2_extra_feedback='static-next-hop-feedback-v1 only (eval L1)')
        value['pipeline_p1'] = p
        value['scope'] = value['scope'].replace('pipeline P2 (v14)', 'pipeline P1 (eval L1) + ECMP v2')
    return value


ext_v14._fix_manifest = _fix_p1
ROW = ext_v14.Row('ext_holdout_p1', 'ext_holdout', ROOT / 'runs/extension-controls-20261222-01/summary.json',
                  ROOT / 'runs/fresh-choice-ext_holdout_p1-prep-20261222-01', ROOT / 'runs/fresh-choice-ext_holdout_p1-20261222-01',
                  repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ext_p1h.sh'])


def main(argv):
    if argv[:1] in (['prepare-offline'], ['check-offline'], ['freeze-ext']) or not argv:
        return ext_v14.main(ROW, argv)
    ext_v14.install_runner(ROW)
    ext_v14.runner.next_payload = ext_v14.run4.next_payload  # P1: A2 gets the eval-L1 findings only
    sys.argv = [sys.argv[0]] + argv
    ext_v14.runner.main()


if __name__ == '__main__':
    main(sys.argv[1:])
