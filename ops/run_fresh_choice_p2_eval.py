"""Row P2-eval24 (docs/GIAO_THUC_PHU_LUC_1.md table, details in docs/GIAO_THUC_PHU_LUC_1d.md): pipeline v14 (P2) frozen as
run in P2-holdout, on the 18 evaluation cases static/OSPF/path, 3 repeats, Qwen2.5-14B. Post-hoc check: the evaluation
cases were seen before P2 was designed, so this row is never the main evidence for P2. Entry point only; the pipeline is
ops/ext_v14.py unchanged; only the case list (evaluation split) and the controls file differ."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

CONTROLS = ROOT / 'results/eval-controls-v2-20261222.json'
ROW = ext_v14.Row('eval_p2', 'evaluation', CONTROLS,
                  ROOT / 'runs/fresh-choice-eval_p2-prep-20261222-01', ROOT / 'runs/fresh-choice-eval_p2-20261222-01',
                  repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_p2_eval.sh',
                                          ROOT / 'scripts/eval_controls.py', ROOT / 'scripts/derive_extension_controls_v2.py'])


def eval_entries(row):
    ok = ext_v14.usable(row)
    rows = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
    return [e for e in rows if e['split'] == 'evaluation' and e['task_group'] in ext_v14.GROUPS and e['case_id'] in ok]


_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['scope'] = ('24-case benchmark, evaluation split, static/OSPF/path (18 cases), pipeline P2 (v14); post-hoc '
                          'check: evaluation cases were seen before P2 was designed (docs/GIAO_THUC_PHU_LUC_1d.md)')
        value['selection_rule'] = 'run once; nothing tuned on it; never the main evidence for P2'
    return value


ext_v14.entries = eval_entries
ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
