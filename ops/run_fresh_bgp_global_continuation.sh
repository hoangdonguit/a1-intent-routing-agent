#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-run}"
case "$action" in
 check|status|stop) exec "$python" ops/continue_fresh_bgp_global.py "$action" ;;
 run|resume) ;;
 *) echo 'Use run/resume/check/status/stop' >&2; exit 2 ;;
esac
"$python" ops/continue_fresh_bgp_global.py check
"$python" scripts/ollama_local.py start
sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-bgp-continuation-health-$(date +%s%N)"
exec sudo "$python" ops/continue_fresh_bgp_global.py "$action"
