"""Row P1-six-A2 (docs/GIAO_THUC_PHU_LUC_1i.md): replaces row P1-six of docs/GIAO_THUC_PHU_LUC_1h.md, which was never
started. Same as P1-six (pipeline P1 = eval L1 + ECMP v2, ops/run_fresh_choice_ext_p1h.py imported unchanged; the 12
extension-2 six-router static/path cases; 3 repeats) but A2 only, for lack of time. Control row for A2 of P2-six.
Fresh cases; run once, nothing tuned on it. Entry point only."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext2_common as x2
import run_fresh_choice_ext_p1h as p1

ext_v14 = x2.ext_v14
METHODS = ('A2',)
NAME, SPLIT, LABEL = 'ext2_six_p1a2', 'ext2_six', 'P1-six-A2'
CONTROLS = ROOT / 'runs/extension2-controls-20261225-01/summary.json'
COMMON = [ROOT / 'ops/ext2_common.py', ROOT / 'scripts/extension2_controls.py', ROOT / 'scripts/build_extension2_benchmark.py',
          ROOT / 'data/extension2/manifest.json', ROOT / 'ops/run_fresh_choice_ext_p1h.py']
p1.ROW = ROW = ext_v14.Row(NAME, SPLIT, CONTROLS, ROOT / f'runs/fresh-choice-{NAME}-prep-20261226-01',
                           ROOT / f'runs/fresh-choice-{NAME}-20261226-01', repeats=3,
                           entry_files=[Path(__file__), Path(__file__).with_suffix('.sh'), *COMMON])
_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        n = len(value['cases'])
        value.update(methods=list(METHODS), trajectories=n * row.repeats, max_calls=n * 6 * row.repeats)
        value['row'] = LABEL
        value['selection_rule'] = 'extension-2: fresh cases, no model has seen them; run once per declared row; nothing tuned on it'
        value['reduction'] = ('A2 only (B1/A1 of P1-six not run), decided for lack of time before any P1-six data; '
                              'docs/GIAO_THUC_PHU_LUC_1i.md')
    if isinstance(value, dict) and set(value) >= {'calls_started', 'trajectories', 'planned'} and not value['trajectories']:
        value = dict(value, planned=len(ext_v14.entries(row)) * len(METHODS) * row.repeats)
    return value


ext_v14._fix_manifest = fix_manifest
ext_v14.runner.METHODS = METHODS

if __name__ == '__main__':
    p1.main(sys.argv[1:])
