"""Row P2-dev: pipeline v14 on ext_dev (12 extension cases, 1 repeat), Qwen2.5-14B. Entry point only; see ops/ext_v14.py.

Actions: prepare-offline | check-offline (prep, no model) | prepare/check/freeze-ext/run/resume/stop/status/recover (runner)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import ext_v14

ROW = ext_v14.Row('ext_dev_v14', 'ext_dev', ROOT / 'runs/extension-controls-20261222-01/summary.json',
                  ROOT / 'runs/fresh-choice-ext_dev_v14-prep-20261222-01', ROOT / 'runs/fresh-choice-ext_dev_v14-20261222-01',
                  repeats=1, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ext_v14d.sh'])

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
