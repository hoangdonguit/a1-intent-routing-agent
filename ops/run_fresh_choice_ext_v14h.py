"""Row P2-holdout (docs/GIAO_THUC_PHU_LUC_1c.md): pipeline v14 frozen as run in P2-dev (no revision), on ext_holdout
(12 cases incl. OSPF, controls criterion v2), 3 repeats, Qwen2.5-14B. Main result of the P2 improvement; paired with
P1-holdout v2 (ops/run_fresh_choice_ext_p1h2.py) on the same cases. Entry point only; see ops/ext_v14.py."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

ROW = ext_v14.Row('ext_holdout_v14', 'ext_holdout', ROOT / 'results/extension-controls-v2-20261221.json',
                  ROOT / 'runs/fresh-choice-ext_holdout_v14-prep-20261221-01', ROOT / 'runs/fresh-choice-ext_holdout_v14-20261221-01',
                  repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ext_v14h.sh',
                                          ROOT / 'scripts/derive_extension_controls_v2.py'])

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
