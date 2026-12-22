"""Row P2-dev-OSPF: pipeline v14 on the 4 OSPF ext_dev cases (1 repeat), controls criterion v2. Supplements row P2-dev,
whose controls v1 excluded OSPF (docs/GIAO_THUC_PHU_LUC_1b.md). Entry point only; see ops/ext_v14.py."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

ext_v14.GROUPS = ('ospf',)
ROW = ext_v14.Row('ext_dev_v14_ospf', 'ext_dev', ROOT / 'results/extension-controls-v2-20261221.json',
                  ROOT / 'runs/fresh-choice-ext_dev_v14_ospf-prep-20261221-01', ROOT / 'runs/fresh-choice-ext_dev_v14_ospf-20261221-01',
                  repeats=1, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ext_v14o.sh',
                                          ROOT / 'scripts/derive_extension_controls_v2.py'])

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
