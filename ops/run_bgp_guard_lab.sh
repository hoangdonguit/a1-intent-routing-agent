#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY=runs/batfish-venv/bin/python
OUT=runs/bgp-action-guard-full-lab-20261122-01
ACTION="${1:-run}"
case "$ACTION" in
  prepare)
    if [[ $# -ne 2 ]]; then
      echo 'Usage: bash ops/run_bgp_guard_lab.sh prepare <source-probe-directory>'
      exit 2
    fi
    exec "$PY" ops/replay_bgp_actions.py prepare --probe "$2" --out "$OUT" ;;
  check|stop|status)
    exec "$PY" ops/replay_bgp_actions.py "$ACTION" --out "$OUT" ;;
  run|resume) ;;
  *) exit 2 ;;
esac
"$PY" ops/replay_bgp_actions.py check --out "$OUT"
"$PY" scripts/batfish_health.py --start --out "$OUT/health-$(date +%s%N)"
sudo "$PY" ops/replay_bgp_actions.py "$ACTION" --out "$OUT" 2>&1 | tee "$OUT/terminal-$(date +%s%N).log"
