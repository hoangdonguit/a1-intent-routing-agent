"""Row eBGP-eval-r23 (docs/GIAO_THUC_PHU_LUC_1g.md): repeats 2 and 3 of row eBGP-eval v2, to meet the 3-run commitment.
Same row as ops/run_fresh_choice_ebgp_eval_v2.py (imported unchanged: same cases, model, prompts, options, hybrid eBGP
grading and its controls guard), new run/prep folders, 2 repeats. Trajectory keys --0/--1 of this run are repeats 2/3;
repeat 1 is run -02. Pooled per case with run -02 only if the initial payloads are byte-identical (checked before run).
Post-hoc on seen eval cases; nothing tuned on it. Entry point only."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import run_fresh_choice_ebgp_eval_v2 as v2

ext_v14 = v2.ext_v14
ROW = ext_v14.Row('eval_ebgp_v2', 'evaluation', v2.ROW.controls,
                  ROOT / 'runs/fresh-choice-eval_ebgp-prep-20261224-03', ROOT / 'runs/fresh-choice-eval_ebgp-20261224-03',
                  repeats=2, entry_files=[*v2.ROW.entry_files, Path(__file__), ROOT / 'ops/run_fresh_choice_ebgp_eval_r23.sh'])
_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['repeats_note'] = ('repeats 2-3 of eBGP-eval v2 (keys --0/--1 here); repeat 1 = '
                                 'runs/fresh-choice-eval_ebgp-20261223-02; pooled per case (docs/GIAO_THUC_PHU_LUC_1g.md)')
        value['pooled_with'] = 'runs/fresh-choice-eval_ebgp-20261223-02'
    return value


ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    if sys.argv[1:2] and sys.argv[1] in ('freeze-ext', 'run', 'resume'):
        v2.require_hybrid_controls(ROW)
    ext_v14.main(ROW, sys.argv[1:])
