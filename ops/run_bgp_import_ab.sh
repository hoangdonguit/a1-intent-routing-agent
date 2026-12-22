#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
"$python" ops/bgp_import_ab.py check
exec sudo "$python" ops/bgp_import_ab.py run
