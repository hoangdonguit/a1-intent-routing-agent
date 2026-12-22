#!/usr/bin/env bash
# Queue v2 (second terminal): wait for the running P2-dev (static/path), then P2-dev-OSPF, then P1-holdout v2.
# Asks the sudo password once and keeps this terminal's sudo ticket alive until the queue ends.
set -euo pipefail
cd "$(dirname "$0")/.."
sudo -v
( while true; do sudo -n true 2>/dev/null; sleep 240; done ) &
keep=$!
trap 'kill $keep 2>/dev/null' EXIT
busy() { pgrep -f 'run_extension_controls|extension_controls.py|run_fresh_choice_ext_v14d' >/dev/null; }
echo "waiting for P2-dev (static/path) to finish ($(date))"
while busy || { sleep 15; busy; }; do sleep 60; done
echo "start P2-dev-OSPF ($(date))"
ops/run_fresh_choice_ext_v14o.sh setup
ops/run_fresh_choice_ext_v14o.sh run
echo "start P1-holdout v2 ($(date))"
ops/run_fresh_choice_ext_p1h2.sh setup
ops/run_fresh_choice_ext_p1h2.sh run
echo "queue done ($(date))"
