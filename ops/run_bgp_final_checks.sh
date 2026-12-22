#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
TASK_PY=runs/batfish-venv/bin/python
if [[ "${1:-}" == --check ]]; then
  "$TASK_PY" ops/run_bgp_semantic_calibration.py check
  "$TASK_PY" ops/run_bgp_compiler_lab.py check
  exit 0
fi
if [[ "$EUID" -ne 0 ]]; then
  echo 'Run from Terminal: sudo bash ops/run_bgp_final_checks.sh' >&2
  exit 2
fi
"$TASK_PY" ops/run_bgp_semantic_calibration.py check
"$TASK_PY" ops/run_bgp_compiler_lab.py check
"$TASK_PY" ops/run_bgp_semantic_calibration.py run
"$TASK_PY" ops/run_bgp_compiler_lab.py run
