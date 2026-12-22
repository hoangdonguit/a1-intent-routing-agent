#!/usr/bin/env bash
# Queue v3 (terminal 1): wait for P1-holdout v2 -> finish P2-dev (resume) -> P2-holdout (setup + run).
# A row that halts on an environment_error (runner stops for review, exit 0) is resumed automatically,
# at most 3 times per row; after that the queue stops and the row is left for manual review.
set -euo pipefail
cd "$(dirname "$0")/.."
sudo -v
( while true; do sudo -n true 2>/dev/null; sleep 240; done ) &
keep=$!
trap 'kill $keep 2>/dev/null' EXIT
complete() {  # all planned trajectories terminal
  python3 -c "import json,sys;s=json.load(open(sys.argv[1]+'/state.json'));d=sum(1 for t in s['trajectories'].values() if t.get('terminal'));print(d,'/',s['planned']);sys.exit(0 if d>=s['planned'] else 1)" "$1"
}
finish() {  # $1 = shell wrapper, $2 = run dir
  local i
  for i in 1 2 3 4; do
    complete "$2" && return 0
    if ((i == 4)); then echo "STOP: $2 still incomplete after 3 resumes; review needed"; exit 1; fi
    echo "resume $1 (attempt $i, $(date))"
    "$1" resume
  done
}
echo "waiting for P1-holdout v2 to finish ($(date))"
while pgrep -f 'run_fresh_choice_ext_p1h2|queue_v2.sh' >/dev/null; do sleep 60; done
finish ops/run_fresh_choice_ext_v14d.sh runs/fresh-choice-ext_dev_v14-20261222-01
echo "start P2-holdout ($(date))"
ops/run_fresh_choice_ext_v14h.sh setup
ops/run_fresh_choice_ext_v14h.sh run
finish ops/run_fresh_choice_ext_v14h.sh runs/fresh-choice-ext_holdout_v14-20261221-01
echo "queue v3 done ($(date))"
