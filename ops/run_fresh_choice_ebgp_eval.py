"""Row eBGP-eval (docs/GIAO_THUC_PHU_LUC_1e.md): the 6 evaluation eBGP cases, Qwen2.5-14B, B1/A1/A2, 1 repeat
(deviation from the 3-run commitment, for machine time: ~10-15 min per eBGP 14B call; at temperature 0 the final
status was identical across the 3 repeats in 36/36 case-method groups of P2-holdout, candidates in 30/36; disclosed), hint level L2 = prompt bgp-fresh-host-source-v5
as in dev v10 (that sentence was written after reading dev errors and is close to the answer; disclosed), router_links,
repair prompt bgp-atomic-repair-v2, 5400 s call deadline. Controls: results/eval-controls-v2-20261222.json.
Fills the gap "eBGP not covered on the evaluation split by 14B". Post-hoc: eval cases were seen before; run once,
nothing tuned on it. Entry point only; ops/ext_v14.py is imported unchanged (path findings are not applied to eBGP)."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

GROUP = 'ebgp_prefix'
ROW = ext_v14.Row('eval_ebgp', 'evaluation', ROOT / 'results/eval-controls-v2-20261222.json',
                  ROOT / 'runs/fresh-choice-eval_ebgp-prep-20261223-01', ROOT / 'runs/fresh-choice-eval_ebgp-20261223-01',
                  repeats=1, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ebgp_eval.sh',
                                          ROOT / 'scripts/eval_controls.py', ROOT / 'scripts/derive_extension_controls_v2.py'])


def eval_entries(row):
    ok = ext_v14.usable(row)
    rows = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
    return [e for e in rows if e['split'] == 'evaluation' and e['task_group'] == GROUP and e['case_id'] in ok]


_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['scope'] = ('24-case benchmark, evaluation split, eBGP (6 cases), 14B, hint level L2 '
                          '(bgp-fresh-host-source-v5); post-hoc, eval cases seen before (docs/GIAO_THUC_PHU_LUC_1e.md)')
        value['selection_rule'] = 'run once; nothing tuned on it; L2 disclosed as close to the answer'
        value['repeats_note'] = ('1 repeat per case/method, deviation from the 3-run commitment for machine time; P2-holdout at temperature 0: '
                                  'status identical across repeats in 36/36 case-method groups, candidates in 30/36; disclosed')
        value['pipeline_p2']['a2_extra_feedback'] = 'none for eBGP (path findings apply to static/OSPF/path only)'
        value['hint_level'] = 'L2'
    return value


ext_v14.entries = eval_entries
ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
