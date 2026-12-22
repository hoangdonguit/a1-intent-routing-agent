#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-mixed-study-20261122-01
ACTION="${1:-run}"
case "$ACTION" in
  prepare|check|stop|status) exec "$PY" ops/bgp_mixed_study.py "$ACTION" ;;
  run|resume) ;;
  *) echo 'Usage: bash ops/run_bgp_mixed_study.sh prepare|check|run|resume|stop|status'; exit 2 ;;
esac
"$PY" ops/bgp_mixed_study.py check
"$PY" scripts/ollama_local.py start
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
log="$OUT/terminal-$(date +%s%N).log"
sudo "$PY" ops/bgp_mixed_study.py "$ACTION" 2>&1 | tee "$log"
