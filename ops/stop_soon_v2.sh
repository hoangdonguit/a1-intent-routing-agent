#!/usr/bin/env bash
# Graceful stop after the current model generation, v2 (docs/GIAO_THUC_PHU_LUC_1h.md): as ops/stop_soon.sh, but detaches every queue_vN.sh (also queue_v10).
# that script's "pgrep -f <pattern>" matched its own command line, so it never saw the runner exit (hang); and it did not
# detach the queue, which could resume the row after STOP. Usage: ops/stop_soon.sh [delay, e.g. 2h | 90m]  (DRY=1: decide only)
# 1) optional sleep; 2) detach queue_v5..v10+; 3) find the row whose restore is pending; 4) wait until the in-flight generation
# has written raw-response.json (it is then being graded, no stream is open) and create STOP: the runner grades that round,
# stops before the next generation and restores labs; nothing is interrupted, resume continues with the next round;
# 5) wait for the runner to exit and print whether it is safe to power off.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -n ${1:-} ]]; then echo "chờ $1 rồi mới dừng ($(date))"; sleep "$1"; fi
[[ -n ${DRY:-} ]] || { pkill -f '^bash .*ops/queue_v[0-9]+\.sh' && echo "queue đã tách (không tự resume nữa)" || echo "queue không chạy"; }
python3 - <<'PY'
import glob, json, os, subprocess, sys, time
from pathlib import Path
def alive():
    return subprocess.run(['pgrep', '-f', r'ops/run_fresh_choice_[a-z0-9_]+\.py (run|resume)'], capture_output=True).returncode == 0
def state(run):
    while True:
        try:
            return json.loads((run / 'state.json').read_text())
        except (json.JSONDecodeError, OSError):
            time.sleep(0.5)
runs = [Path(p).parent for p in glob.glob('runs/fresh-choice-*/state.json')]
pending = [r for r in runs if state(r).get('restore', {}).get('status') == 'pending']
if not alive():
    print('runner không chạy.', 'Hàng còn restore pending: ' + ', '.join(map(str, pending)) if pending else 'Không hàng nào pending.')
    print('AN TOÀN ĐỂ TẮT MÁY' if not pending else 'CHƯA AN TOÀN: có hàng pending mà runner đã chết -> báo lại, cần recover')
    sys.exit(0)
if len(pending) != 1:
    print('Không xác định được hàng đang chạy:', pending); sys.exit(1)
run = pending[0]
print('hàng đang chạy:', run, flush=True)
if os.environ.get('DRY'):
    print('DRY: không tạo STOP'); sys.exit(0)
while True:
    if not alive():
        print('runner đã tự dừng'); break
    inf = state(run).get('inflight') or {}
    d = inf.get('directory')
    if d and (Path(d) / 'raw-response.json').exists():
        (run / 'STOP').touch()
        print(time.strftime('%H:%M:%S'), 'đã tạo STOP; đang chấm vòng:', d, flush=True); break
    time.sleep(3)
for _ in range(3600):
    if not alive():
        break
    time.sleep(1)
s = state(run)
print('runner còn chạy:', alive(), '| restore:', s['restore']['status'], '| inflight:', s.get('inflight'),
      '| đã xong', sum(1 for t in s['trajectories'].values() if t.get('terminal')), '/', s['planned'])
ok = not alive() and s['restore']['status'] == 'pass' and not s.get('inflight')
print('AN TOÀN ĐỂ TẮT MÁY' if ok else 'CHƯA AN TOÀN: xem state.json trước khi tắt máy')
PY
