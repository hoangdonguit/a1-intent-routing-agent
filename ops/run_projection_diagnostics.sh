#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-run}"
case "$action" in
  status|stop|check) exec "$python" ops/replay_projection_diagnostics.py "$action" ;;
  run|resume) ;;
  *) echo 'Use run/resume/status/stop/check' >&2; exit 2 ;;
esac
"$python" ops/replay_projection_diagnostics.py check
sudo "$python" scripts/batfish_health.py --start --out "runs/projection-health-$(date +%s%N)"
exec sudo "$python" ops/replay_projection_diagnostics.py "$action"
