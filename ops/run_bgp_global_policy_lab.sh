#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=runs/batfish-venv/bin/python
"$python" ops/bgp_global_policy_lab.py check
sudo "$python" scripts/batfish_health.py --start --out "runs/bgp-global-policy-health-$(date +%s%N)"
exec sudo "$python" ops/bgp_global_policy_lab.py run
