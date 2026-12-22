#!/usr/bin/env bash
# Queue: wait until the extension controls + P2-dev chain has finished, then run P1-holdout. Run in a second terminal.
# Asks the sudo password once now and keeps this terminal's sudo ticket alive until the queue ends.
set -euo pipefail
cd "$(dirname "$0")/.."
sudo -v
( while true; do sudo -n true 2>/dev/null; sleep 240; done ) &
keep=$!
trap 'kill $keep 2>/dev/null' EXIT
busy() { pgrep -f 'run_extension_controls|extension_controls.py|run_fresh_choice_ext_v14d' >/dev/null; }
echo "waiting for controls + P2-dev to finish ($(date))"
while busy || { sleep 15; busy; }; do sleep 60; done
echo "start P1-holdout ($(date))"
ops/run_fresh_choice_ext_p1h.sh setup
ops/run_fresh_choice_ext_p1h.sh run
