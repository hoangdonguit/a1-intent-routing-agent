#!/usr/bin/env bash
# Row P2-dev-OSPF (4 OSPF ext_dev cases, 1 repeat). Sequence: setup (offline) -> run. stop/status/recover/resume as for eval runs.
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
entry=ops/run_fresh_choice_ext_v14o.py
prep=runs/fresh-choice-ext_dev_v14_ospf-prep-20261221-01
action="${1:-status}"
if (($#)); then shift; fi
case "$action" in
  setup)
    "$python" "$entry" prepare-offline
    "$python" "$entry" prepare --prep "$prep" --arm treatment
    "$python" "$entry" freeze-ext
    "$python" "$entry" check ;;
  check|stop|status)
    exec "$python" "$entry" "$action" "$@" ;;
  recover)
    exec sudo "$python" "$entry" recover "$@" ;;
  run|resume)
    "$python" "$entry" check
    "$python" scripts/ollama_local.py start
    sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-choice-ext_dev_v14_ospf-health-$(date +%s%N)"
    exec sudo "$python" "$entry" "$action" "$@" ;;
  *) echo 'Use setup/check/run/resume/stop/status/recover' >&2; exit 2 ;;
esac
