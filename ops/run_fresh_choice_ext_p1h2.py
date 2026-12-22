"""Row P1-holdout (bản 2): as ops/run_fresh_choice_ext_p1h.py but with controls criterion v2, so the 4 OSPF holdout cases
are included (12 cases, 3 repeats). Replaces the never-run p1h row (docs/GIAO_THUC_PHU_LUC_1b.md)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import run_fresh_choice_ext_p1h as p1

p1.ROW = p1.ext_v14.Row('ext_holdout_p1', 'ext_holdout', ROOT / 'results/extension-controls-v2-20261221.json',
                        ROOT / 'runs/fresh-choice-ext_holdout_p1-prep-20261221-02', ROOT / 'runs/fresh-choice-ext_holdout_p1-20261221-02',
                        repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ext_p1h2.sh', ROOT / 'ops/run_fresh_choice_ext_p1h.py',
                                                ROOT / 'scripts/derive_extension_controls_v2.py'])

if __name__ == '__main__':
    p1.main(sys.argv[1:])
