#!/usr/bin/env bash
# Row ABL-noNH (A2 only, 8 ext_holdout static/path cases, 3 repeats, P2 without next hop in path_deviation). Sequence: setup (offline) -> run. stop/status/recover/resume as for other rows.
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
entry=ops/run_fresh_choice_ablation_nonh.py
prep=runs/fresh-choice-ablation_nonh-prep-20261223-01
action="${1:-status}"
if (($#)); then shift; fi
case "$action" in
  setup)
    "$python" "$entry" prepare-offline
    "$python" "$entry" prepare --prep "$prep" --arm treatment
    "$python" "$entry" freeze-ext
    "$python" "$entry" check ;;
  check|stop|status)
    exec "$python" "$entry" "$action" "$@" ;;
  recover)
    exec sudo "$python" "$entry" recover "$@" ;;
  run|resume)
    "$python" "$entry" check
    "$python" scripts/ollama_local.py start
    sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-choice-ablation_nonh-health-$(date +%s%N)"
    exec sudo "$python" "$entry" "$action" "$@" ;;
  *) echo 'Use setup/check/run/resume/stop/status/recover' >&2; exit 2 ;;
esac
