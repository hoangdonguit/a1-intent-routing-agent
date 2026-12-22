#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-object-study-20261122-01
ACTION="${1:-calibrate}"
case "$ACTION" in
  prepare|check|status|stop)
    exec "$PY" ops/bgp_object_study.py "$ACTION" --out "$OUT"
    ;;
  calibrate|run|resume) ;;
  *) echo 'Usage: bash ops/run_bgp_object_study.sh prepare|check|calibrate|run|resume|stop|status'; exit 2 ;;
esac
"$PY" ops/bgp_object_study.py check --out "$OUT"
if [[ "$ACTION" == run || "$ACTION" == resume ]]; then
  "$PY" scripts/ollama_local.py start
fi
# Calibration never generates; generation is a separate explicit action.
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
log="$OUT/terminal-$ACTION-$(date +%s%N).log"
sudo "$PY" ops/bgp_object_study.py "$ACTION" --out "$OUT" --calls 2 2>&1 | tee "$log"
