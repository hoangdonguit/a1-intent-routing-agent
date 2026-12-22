#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
action="${1:-status}"
if (($#)); then shift; fi
case "$action" in
  prepare|check|stop|status|freeze-eval)
    exec "$python" ops/run_fresh_choice_eval_l1.py "$action" "$@" ;;
  recover)
    exec sudo "$python" ops/run_fresh_choice_eval_l1.py recover "$@" ;;
  run|resume)
    "$python" ops/run_fresh_choice_eval_l1.py check "$@"
    if true; then
      "$python" scripts/ollama_local.py start
    fi
    sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-choice-eval_l1-health-$(date +%s%N)"
    exec sudo "$python" ops/run_fresh_choice_eval_l1.py "$action" "$@" ;;
  *) echo 'Use prepare/check/freeze-eval/run/resume/stop/status/recover' >&2; exit 2 ;;
esac
