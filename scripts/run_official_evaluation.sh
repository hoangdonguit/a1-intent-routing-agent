#!/usr/bin/env bash
# Prepared only; require the frozen reviewed readiness snapshot before any run.
set -euo pipefail
cd /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent
python3 - <<'PY'
import json,hashlib
from pathlib import Path
p=Path('runs/evaluation-peering-parity-20261112-01')
d=json.loads((p/'decision.json').read_text())
assert d['status']=='READY', 'Official benchmark BLOCKED: '+str(d['blockers'])
s=json.loads((p/'snapshot.json').read_text())
for name,h in s['hashes'].items():
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h, 'Frozen source changed: '+name
for mode in ('structured','vietnamese'):
 assert not Path('runs/evaluation-official-'+mode+'-01').exists(), 'Output exists; inspect explicit resume or use a new linked run'
PY
for mode in structured vietnamese; do
  methods=(B1 A1 A2)
  expected=216
  if [[ "$mode" == structured ]]; then methods=(B0 B1 A1 A2); expected=288; fi
  set +e
  sudo /home/xuandong/4_Ai_UngDung/Doan/a1-intent-routing-agent/runs/batfish-venv/bin/python \
    scripts/run_benchmark.py --split evaluation --method "${methods[@]}" \
    --input-mode "$mode" --repeat 3 --prompt-version frr-system-v1 --output-budget 2048 \
    --reference-evidence runs/evaluation-controls-official-01/references \
    --fault-evidence runs/evaluation-controls-official-01/faults/summary.json \
    --out "runs/evaluation-official-${mode}-01"
  code=$?
  set -e
  if [[ "$code" -gt 2 ]]; then exit "$code"; fi
  python3 - "$mode" "$expected" <<'PY'
import json,sys
from pathlib import Path
p=Path('runs/evaluation-official-'+sys.argv[1]+'-01')
r=json.loads((p/'results.json').read_text());restore=json.loads((p/'restore.json').read_text())
assert len(r)==int(sys.argv[2]), 'Incomplete run; preserve output and inspect first failed action'
assert isinstance(restore.get('restored'),str), 'Restore failed; do not start next mode'
assert json.loads((Path(restore['restored'])/'summary.json').read_text())['status']=='pass', 'Restore evidence not pass'
assert not any(x['status'] in ('environment_error','adapter_error','solver_timeout','verification_pending') for x in r), 'Infrastructure/coverage blocked; inspect before next mode'
assert all(x['method']=='B0' and x['task_group'] in ('ospf','ebgp_prefix') for x in r if x['status']=='unsupported'), 'Unexpected unsupported coverage'
PY
done
