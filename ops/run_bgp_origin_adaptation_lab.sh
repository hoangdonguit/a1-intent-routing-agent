#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-origin-adaptation-full-lab-20261124-01
ACTION="${1:-run}"
case "$ACTION" in
  prepare|check|stop|status) exec "$PY" ops/replay_bgp_origin_adaptation.py "$ACTION" ;;
  run|resume) ;;
  *) exit 2 ;;
esac
"$PY" ops/replay_bgp_origin_adaptation.py check
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
sudo "$PY" ops/replay_bgp_origin_adaptation.py "$ACTION" 2>&1 | tee "$OUT/terminal-$(date +%s%N).log"
