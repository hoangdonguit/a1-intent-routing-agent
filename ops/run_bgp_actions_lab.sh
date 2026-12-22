#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-actions-full-lab-20261122-01
ACTION="${1:-run}"
case "$ACTION" in
  prepare|check|status|stop) exec "$PY" ops/replay_bgp_actions.py "$ACTION" ;;
  run|resume) ;;
  *) exit 2 ;;
esac
"$PY" ops/replay_bgp_actions.py check
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
sudo "$PY" ops/replay_bgp_actions.py "$ACTION" 2>&1 | tee "$OUT/terminal-$(date +%s%N).log"
