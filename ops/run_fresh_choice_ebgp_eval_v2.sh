#!/usr/bin/env bash
# Row eBGP-eval v2 (official grader for eval eBGP; 6 evaluation eBGP cases, 14B, L2, 1 repeat; post-hoc). Sequence: setup (offline) -> run. stop/status/recover/resume as for other rows.
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
entry=ops/run_fresh_choice_ebgp_eval_v2.py
prep=runs/fresh-choice-eval_ebgp-prep-20261223-02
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
    sudo "$python" scripts/batfish_health.py --start --out "runs/fresh-choice-eval_ebgp_v2-health-$(date +%s%N)"
    exec sudo "$python" "$entry" "$action" "$@" ;;
  *) echo 'Use setup/check/run/resume/stop/status/recover' >&2; exit 2 ;;
esac
