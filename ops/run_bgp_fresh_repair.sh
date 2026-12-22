#!/usr/bin/env bash
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
TASK_PY=runs/batfish-venv/bin/python
TASK_RUN=runs/bgp-fresh-policy-repair-20261117
TASK_ARGS=(--source runs/dev-bgp-host-lans-v8-20261117 --calibration runs/policy-reference-calibration-20261117-02 --explicit-repair --fresh-from-intent --case dev_ebgp_prefix_02 --out "$TASK_RUN/generation")
if [[ "${1:-}" == --check ]]; then
    "$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}" --prepare-only
    exit 0
fi
if [[ -e "$TASK_RUN" ]]; then
    echo "Output exists: $TASK_RUN; preserve it and inspect before another run." >&2
    exit 2
fi
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}" --prepare-only
mkdir -p "$TASK_RUN"
exec > >(tee "$TASK_RUN/terminal.log") 2>&1
echo 'Dev diagnostic: BGP02 only, one fresh regeneration with real errors; failed assistant config omitted; not standard A2 or a full benchmark; no sudo/lab.'
"$TASK_PY" scripts/ollama_local.py start
"$TASK_PY" scripts/batfish_health.py --start --out "$TASK_RUN/batfish-health"
"$TASK_PY" scripts/dev_bgp_saved_repair.py "${TASK_ARGS[@]}"
echo "Finished. Summary: $TASK_RUN/generation/summary.json"
echo 'Do not run old lab plans. Review these new results before preparing a new lab replay.'
