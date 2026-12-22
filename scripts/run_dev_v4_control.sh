#!/usr/bin/env bash
# Dev-only prompt comparison against completed v1; no official evaluation writes.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
arguments=(--split dev --method B1 A1 A2 --repeat 3 --input-mode vietnamese
  --prompt-version frr-system-v4-explicit-policy --context-window 12288 --output-budget 3072
  --reference-evidence runs/acceptance-20261114/dev-regrade-v3-canonical/references
  --fault-evidence runs/acceptance-20261114/dev-regrade-v3-canonical/faults/summary-verified.json
  --out runs/dev-v4-controlled-20261116 --resume)
runs/batfish-venv/bin/python scripts/run_benchmark.py "${arguments[@]}" --manifest-only
if [[ "${1:-}" == "--check" ]]; then exit 0; fi
sudo runs/batfish-venv/bin/python scripts/run_benchmark.py "${arguments[@]}" \
  2>&1 | tee runs/dev-v4-controlled-20261116/terminal.log
