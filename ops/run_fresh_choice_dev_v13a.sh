#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-status}"
if (($#)); then shift; fi
case "$action" in
  prepare|check|stop|status|reuse-calibration)
    exec "$python" ops/run_fresh_choice_dev_v13a.py "$action" "$@" ;;
  recover)
    exec sudo "$python" ops/run_fresh_choice_dev_v13a.py recover "$@" ;;
  calibrate|run|resume)
    "$python" ops/run_fresh_choice_dev_v13a.py check "$@"
    if [[ "$action" != calibrate ]]; then
      "$python" scripts/ollama_local.py start
    fi
    sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-choice-v13a-health-$(date +%s%N)"
    exec sudo "$python" ops/run_fresh_choice_dev_v13a.py "$action" "$@" ;;
  *) echo 'Use prepare/check/calibrate/run/resume/stop/status/recover' >&2; exit 2 ;;
esac
