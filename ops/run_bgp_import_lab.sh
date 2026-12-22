#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-native-import-full-lab-20261122-01
ACTION="${1:-run}"
case "$ACTION" in
  prepare|check|stop|status) exec "$PY" ops/replay_bgp_import.py "$ACTION" ;;
  run|resume) ;;
  *) exit 2 ;;
esac
"$PY" ops/replay_bgp_import.py check
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
sudo "$PY" ops/replay_bgp_import.py "$ACTION" 2>&1 | tee "$OUT/terminal-$(date +%s%N).log"
