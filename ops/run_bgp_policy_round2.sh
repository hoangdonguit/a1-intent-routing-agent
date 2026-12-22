#!/usr/bin/env bash
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
TASK_PY=runs/batfish-venv/bin/python
TASK_RUN=runs/bgp-policy-round2-20261117
TASK_ARGS=(--source runs/bgp-context-repair-20261117/generation --case dev_ebgp_prefix_02 --rechecked-feedback runs/bgp-policy-round2-feedback-20261117/feedback-manifest.json --explicit-repair --out "$TASK_RUN/generation")
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}" --prepare-only
if [[ "${1:-}" == --check ]]; then exit 0; fi
if [[ -e "$TASK_RUN" ]]; then
  echo "Output exists: $TASK_RUN; preserve and inspect it before another run." >&2
  exit 2
fi
mkdir -p "$TASK_RUN"
exec > >(tee "$TASK_RUN/terminal.log") 2>&1
echo 'Dev BGP02 repair round2 only: initial v9 prompt/model/options + latest real model config + actual full-lab/Batfish prefix violations. BGP01 already full pass, not regenerated. No sudo/lab.'
"$TASK_PY" scripts/ollama_local.py start
"$TASK_PY" scripts/batfish_health.py --start --out "$TASK_RUN/batfish-health"
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}"
echo "Finished. Summary: $TASK_RUN/generation/summary.json"
echo 'Inspect before preparing a new lab replay; preserve every prior round and negative result.'
