#!/usr/bin/env bash
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
TASK_PY=runs/batfish-venv/bin/python
TASK_RUN=runs/bgp-deny-policy-v9-20261117
"$TASK_PY" -c 'import json; from pathlib import Path; p=Path("runs/bgp-deny-sequence-controls-20261117/summary.json"); d=json.loads(p.read_text()); assert d["all_offline_controls_pass"], "FRR/Batfish controls not ready"; print("Both independent offline policy controls passed; no lab/full-pass claim.")'
TASK_ARGS=(--recipe v9 --out "$TASK_RUN/generation")
"$TASK_PY" scripts/dev_bgp_recipe_probe.py "${TASK_ARGS[@]}" --prepare-only
if [[ "${1:-}" == --check ]]; then exit 0; fi
if [[ -e "$TASK_RUN" ]]; then
  echo "Output exists: $TASK_RUN; preserve it and inspect before another run." >&2
  exit 2
fi
mkdir -p "$TASK_RUN"
exec > >(tee "$TASK_RUN/terminal.log") 2>&1
echo 'Dev v9: two initial calls, same public input/model/options as v8, new generic policy prompt. No sudo/lab, no official evaluation.'
"$TASK_PY" scripts/ollama_local.py start
"$TASK_PY" scripts/batfish_health.py --start --out "$TASK_RUN/batfish-health"
"$TASK_PY" scripts/dev_bgp_recipe_probe.py "${TASK_ARGS[@]}"
echo "Finished. Summary: $TASK_RUN/generation/summary.json"
echo 'Review before lab; do not rerun old plans or select best results across versions.'
