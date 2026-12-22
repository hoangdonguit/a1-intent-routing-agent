#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-run}"
case "$action" in
  check|status|stop) exec "$python" ops/replay_one_policy_4b.py "$action" ;;
  run|resume) ;;
  *) echo 'Use run/resume/check/status/stop' >&2; exit 2 ;;
esac
"$python" ops/replay_one_policy_4b.py check
sudo "$python" scripts/batfish_health.py --start --out "runs/one-policy-health-$(date +%s%N)"
exec sudo "$python" ops/replay_one_policy_4b.py "$action"
