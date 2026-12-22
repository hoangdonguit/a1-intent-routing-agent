#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-run}"
case "$action" in
 check|status|stop) exec "$python" ops/fresh_bgp_dev_v2.py "$action" ;;
 run|resume) ;;
 *) echo 'Use run/resume/check/status/stop' >&2; exit 2 ;;
esac
"$python" ops/fresh_bgp_dev_v2.py check
"$python" scripts/ollama_local.py start
sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-bgp-v2-health-$(date +%s%N)"
exec sudo "$python" ops/fresh_bgp_dev_v2.py "$action"
