"""Row P2-triOSPF (docs/GIAO_THUC_PHU_LUC_1h.md): pipeline P2 (ops/ext_v14.py, unchanged) on the 5 fresh extension-2 OSPF
cases of triangle3, B1/A1/A2, 3 repeats. Reference row for OSPF-cost-val (A2 + OSPF cost findings, same cases).
Fresh cases; run once, nothing tuned on it. Entry point only."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext2_common as x2

ext_v14 = x2.ext_v14
ext_v14.GROUPS = ('ospf',)
NAME, SPLIT, LABEL = 'ext2_tri_ospf_p2', 'ext2_tri_ospf', 'P2-triOSPF'
CONTROLS = ROOT / 'runs/extension2-controls-20261225-01/summary.json'
COMMON = [ROOT / 'ops/ext2_common.py', ROOT / 'scripts/extension2_controls.py', ROOT / 'scripts/build_extension2_benchmark.py',
          ROOT / 'data/extension2/manifest.json']
ROW = ext_v14.Row(NAME, SPLIT, CONTROLS, ROOT / f'runs/fresh-choice-{NAME}-prep-20261225-01', ROOT / f'runs/fresh-choice-{NAME}-20261225-01',
                  repeats=3, entry_files=[Path(__file__), Path(__file__).with_suffix('.sh'), *COMMON])
_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['row'] = LABEL
        value['selection_rule'] = 'extension-2: fresh cases, no model has seen them; run once per declared row; nothing tuned on it'
    return value


ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
