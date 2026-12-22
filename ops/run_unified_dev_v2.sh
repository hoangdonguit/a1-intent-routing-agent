#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-status}"
if (($#)); then shift; fi
case "$action" in
  prepare|check|reuse-calibration|freeze|stop|status|report)
    exec "$python" ops/unified_dev_v2.py "$action" "$@" ;;
  calibrate|run|resume)
    "$python" ops/unified_dev_v2.py check "$@"
    if [[ "$action" != calibrate ]]; then "$python" scripts/ollama_local.py start; fi
    sudo "$python" scripts/batfish_health.py --start --out "runs/unified-v2-health-$(date +%s%N)"
    exec sudo "$python" ops/unified_dev_v2.py "$action" "$@" ;;
  *) echo 'Use prepare/check/reuse-calibration/calibrate/freeze/run/resume/stop/status/report' >&2; exit 2 ;;
esac
