#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
"$python" ops/run_dev_hybrid.py check
"$python" scripts/ollama_local.py start
sudo "$python" scripts/batfish_health.py --start --out "runs/dev-hybrid-startup-$(date +%s%N)"
exec sudo "$python" ops/continue_dev_hybrid.py
