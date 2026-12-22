#!/usr/bin/env bash
# Reference/fault controls for the extension cases. No model call. Needs sudo (real lab).
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
out="${1:-runs/extension-controls-20261222-01}"
sudo "$python" scripts/batfish_health.py --start --out "runs/extension-controls-health-$(date +%s%N)"
exec sudo "$python" scripts/extension_controls.py --out "$out"
