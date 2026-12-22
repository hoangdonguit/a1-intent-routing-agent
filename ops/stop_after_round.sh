#!/usr/bin/env bash
# Graceful stop for a fresh-choice run: wait until the in-flight model generation has completed (raw-response.json
# written), then create STOP. The runner finishes grading that round, saves it, stops before the next generation and
# restores the lab. Nothing is interrupted, so 'resume' continues from the next round with no lost or E-marked attempt.
# Usage: ops/stop_after_round.sh <run dir> [runner process pattern, default run_fresh_choice_ext_p1h2.py]
set -euo pipefail
run="${1:?run dir}"; pattern="${2:-run_fresh_choice_ext_p1h2.py}"
echo "waiting for the current generation in $run to finish ($(date))"
while true; do
  d=$(python3 -c "import json,sys;i=json.load(open(sys.argv[1]+'/state.json')).get('inflight') or {};print(i.get('directory',''))" "$run")
  if [[ -n "$d" && -e "$d/raw-response.json" ]]; then
    touch "$run/STOP"; echo "STOP set ($(date)); in-flight: $d. The runner stops after grading this round."; break
  fi
  sleep 3
done
while pgrep -f "$pattern" >/dev/null; do sleep 10; done
echo "runner exited ($(date)). Status:"
python3 -c "import json,sys;s=json.load(open(sys.argv[1]+'/state.json'));print('done',sum(1 for t in s['trajectories'].values() if t.get('terminal')),'/',s['planned'],'restore',s['restore'].get('status'),'inflight',s.get('inflight'))" "$run"
