#!/usr/bin/env bash
# Full lab controls only. No generation, no official-run writes, no auto retry.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
source_dir="runs/acceptance-20261114/ebgp-controls-v2"
python3 - "$source_dir/plan.json" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text())
assert len(p['entries'])==12
for name,expected in p['sha256'].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected, 'Frozen input/code drift: '+name
print('12 frozen dev controls verified. No model generation. Restore runs in finally.')
PY
if [[ "${1:-}" == "--check" ]]; then exit 0; fi
test ! -e runs/acceptance-20261114/ebgp-lab-v2
sudo runs/batfish-venv/bin/python scripts/calibrate_ebgp.py run \
  --source "$source_dir" --out runs/acceptance-20261114/ebgp-lab-v2 --lab \
  2>&1 | tee runs/acceptance-20261114/ebgp-lab-v2-terminal.log
