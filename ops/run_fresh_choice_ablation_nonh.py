"""Row ABL-noNH (docs/GIAO_THUC_PHU_LUC_1e.md): ablation of the A2 extra feedback of pipeline P2 (v14).
A2 only, on the 8 ext_holdout static/path cases (controls criterion v2), 3 repeats, Qwen2.5-14B; everything as in
P2-holdout except that the path_deviation findings carry no out_interface / next_hop_address
(src/a1_intent_routing/path_deviation_feedback_v2_nonh.py). Paired with the A2 trajectories of P2-holdout on the same
cases. Question: does the A2 gain come from localization (router, required next node) or from being given the next hop?
Entry point only; ops/ext_v14.py is imported unchanged."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import ext_v14
from a1_intent_routing import path_deviation_feedback_v2_nonh as nonh

GROUPS = ('static', 'path_regression')
METHODS = ('A2',)
ROW = ext_v14.Row('ablation_nonh', 'ext_holdout', ROOT / 'results/extension-controls-v2-20261221.json',
                  ROOT / 'runs/fresh-choice-ablation_nonh-prep-20261223-01', ROOT / 'runs/fresh-choice-ablation_nonh-20261223-01',
                  repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ablation_nonh.sh',
                                          ROOT / 'src/a1_intent_routing/path_deviation_feedback_v2_nonh.py'])
_entries = ext_v14.entries


def entries(row):
    return [e for e in _entries(row) if e['task_group'] in GROUPS]


_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        n = len(value['cases'])
        value.update(methods=list(METHODS), trajectories=n * row.repeats, max_calls=n * 6 * row.repeats)
        value['scope'] = ('ablation ABL-noNH: ext_holdout static/path (8 cases), A2 only, P2 (v14) with path_deviation '
                          'findings without next hop (docs/GIAO_THUC_PHU_LUC_1e.md)')
        value['selection_rule'] = 'run once; nothing tuned on it; compared with P2-holdout A2 on the same cases'
        value['pipeline_p2']['a2_extra_feedback'] = nonh.VERSION
        value['ablation'] = {'dropped_fields': list(nonh.DROPPED), 'reference_row': 'runs/fresh-choice-ext_holdout_v14-20261221-01 (A2)'}
    if isinstance(value, dict) and set(value) >= {'calls_started', 'trajectories', 'planned'} and not value['trajectories']:
        value = dict(value, planned=len(entries(row)) * len(METHODS) * row.repeats)
    return value


ext_v14.entries = entries
ext_v14._fix_manifest = fix_manifest
ext_v14.pdv2 = nonh
ext_v14.runner.METHODS = METHODS

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
