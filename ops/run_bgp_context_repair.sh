#!/usr/bin/env bash
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
TASK_PY=runs/batfish-venv/bin/python
TASK_RUN=runs/bgp-context-repair-20261117
TASK_ARGS=(--source runs/bgp-deny-policy-v9-20261117/generation --rechecked-feedback runs/bgp-context-order-probe-20261117/feedback-manifest.json --explicit-repair --out "$TASK_RUN/generation")
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}" --prepare-only
if [[ "${1:-}" == --check ]]; then exit 0; fi
if [[ -e "$TASK_RUN" ]]; then
    echo "Output exists: $TASK_RUN; preserve and inspect it before another run." >&2
    exit 2
fi
mkdir -p "$TASK_RUN"
exec > >(tee "$TASK_RUN/terminal.log") 2>&1
echo 'Dev only: one repair per original v9 candidate, same initial prompt/model/options; real FRR context hints, no counterfactual configs sent to model, no sudo/lab.'
"$TASK_PY" scripts/ollama_local.py start
"$TASK_PY" scripts/batfish_health.py --start --out "$TASK_RUN/batfish-health"
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}"
echo "Finished. Summary: $TASK_RUN/generation/summary.json"
echo 'Review both results before any lab replay. Original v9 and diagnostic copies remain separate.'
