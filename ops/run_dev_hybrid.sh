#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
action="${1:-status}"
if (($#)); then shift; fi
python="runs/batfish-venv/bin/python"
case "$action" in
  prepare|check|stop|status|freeze)
    exec "$python" ops/run_dev_hybrid.py "$action" "$@" ;;
  calibrate|run|resume)
    "$python" ops/run_dev_hybrid.py check "$@"
    if [[ "$action" != calibrate ]]; then
      "$python" scripts/ollama_local.py start
    fi
    sudo "$python" scripts/batfish_health.py --start --out "runs/dev-hybrid-startup-$(date +%s%N)"
    exec sudo "$python" ops/run_dev_hybrid.py "$action" "$@" ;;
  *) echo "Use prepare/check/calibrate/freeze/run/resume/stop/status" >&2; exit 2 ;;
esac
