"""Row OSPF-cost-val (docs/GIAO_THUC_PHU_LUC_1h.md): validation of hạng mục 3. A2 only, the 5 fresh extension-2 OSPF cases
of triangle3, 3 repeats; P2 + OSPF cost-mechanism findings exactly as frozen in row OSPF-cost-dev
(ops/run_fresh_choice_ospf_cost_dev.py and src/a1_intent_routing/ospf_cost_feedback_v1.py, imported unchanged).
Paired by case with A2 of P2-triOSPF. Fresh cases; run once, nothing tuned on it. Entry point only."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext2_common as x2
import run_fresh_choice_ospf_cost_dev as costdev

ext_v14 = x2.ext_v14
NAME, SPLIT, LABEL = 'ext2_tri_ospf_cost', 'ext2_tri_ospf', 'OSPF-cost-val'
CONTROLS = ROOT / 'runs/extension2-controls-20261225-01/summary.json'
COMMON = [ROOT / 'ops/ext2_common.py', ROOT / 'scripts/extension2_controls.py', ROOT / 'scripts/build_extension2_benchmark.py',
          ROOT / 'data/extension2/manifest.json', ROOT / 'ops/run_fresh_choice_ospf_cost_dev.py',
          ROOT / 'src/a1_intent_routing/ospf_cost_feedback_v1.py']
ROW = ext_v14.Row(NAME, SPLIT, CONTROLS, ROOT / f'runs/fresh-choice-{NAME}-prep-20261225-01', ROOT / f'runs/fresh-choice-{NAME}-20261225-01',
                  repeats=3, entry_files=[Path(__file__), Path(__file__).with_suffix('.sh'), *COMMON])
_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['row'] = LABEL
        value['scope'] = ('OSPF-cost-val: extension-2 fresh OSPF (5 cases, triangle3), A2 only, P2 + OSPF cost-mechanism findings '
                          '(docs/GIAO_THUC_PHU_LUC_1h.md)')
        value['selection_rule'] = 'validation of the treatment frozen in OSPF-cost-dev; fresh cases; run once; nothing tuned on it'
        value['ospf_cost_feedback']['reference_row'] = 'runs/fresh-choice-ext2_tri_ospf_p2-20261225-01 (A2)'
    return value


ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
