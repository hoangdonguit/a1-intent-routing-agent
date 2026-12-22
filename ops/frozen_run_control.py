"""Pause a frozen benchmark at its health gate; never interrupt a live trial.

Kept outside scripts/src so the already-running experiment manifest stays exact.
Linux only. stop/resume need the runner's user (normally sudo). No grading edits.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text())


def process(pid):
    try:
        base = Path('/proc')/str(pid)
        fields = (base/'stat').read_text().rsplit(')', 1)[1].split()
        return {'pid': int(pid), 'state': fields[0], 'ppid': int(fields[1]),
                'start': fields[19], 'argv': (base/'cmdline').read_bytes().decode().strip('\0').split('\0'),
                'cwd': Path(os.readlink(base/'cwd'))}
    except (OSError, ValueError, IndexError):
        return None


def script_path(proc):
    if not proc or not proc['argv'] or not Path(proc['argv'][0]).name.startswith('python'):
        return None
    return next(((proc['cwd']/arg).resolve() for arg in proc['argv'][1:] if arg.endswith('.py')), None)


def runners(run):
    found = []
    for path in Path('/proc').iterdir():
        if not path.name.isdecimal():
            continue
        proc = process(path.name)
        if script_path(proc) != ROOT/'scripts/run_benchmark.py':
            continue
        argv = proc['argv']
        if '--out' in argv and (proc['cwd']/argv[argv.index('--out')+1]).resolve() == run:
            found.append(proc)
    return found


def trials(run):
    manifest = read(run/'manifest.json')
    completed, incomplete = [], []
    for cid in manifest['cases']:
        for repeat in range(manifest['repeats']):
            for method in manifest['methods']:
                directory = run/f'{cid}-{method}-{repeat}'
                if directory.exists():
                    try:
                        row = read(directory/'summary.json')
                        assert (row['case_id'], row['method'], row['repeat']) == (cid, method, repeat)
                        completed.append((directory, row))
                    except (OSError, ValueError, AssertionError, KeyError):
                        incomplete.append(str(directory))
    return manifest, completed, incomplete


def inspect(run):
    manifest, completed, incomplete = trials(run)
    drift = [name for name, digest in manifest['hashes'].items()
             if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest]
    active = runners(run)
    restore_ok = False
    try:
        restore = run/'restore.json'
        restore_ok = read(Path(read(restore)['restored'])/'summary.json')['status'] == 'pass'
        latest = max((p/'summary.json').stat().st_mtime_ns for p, _ in completed) if completed else 0
        restore_ok = restore_ok and restore.stat().st_mtime_ns >= latest
        saved = read(run/'results.json')
        restore_ok = restore_ok and sorted(saved, key=lambda r:(r['case_id'],r['method'],r['repeat'])) == sorted([r for _,r in completed], key=lambda r:(r['case_id'],r['method'],r['repeat']))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    planned = len(manifest['cases'])*len(manifest['methods'])*manifest['repeats']
    safe = not active and not incomplete and not drift and restore_ok
    return {'at': datetime.now().astimezone().isoformat(), 'run': str(run),
            'state': 'RUNNING' if active else ('COMPLETE_SAFE' if safe and len(completed)==planned else 'STOPPED_SAFE' if safe else 'NEEDS_INSPECTION'),
            'safe_to_shutdown': safe, 'completed': len(completed), 'planned': planned,
            'runner_pids': [p['pid'] for p in active], 'incomplete_trials': incomplete,
            'source_drift': drift, 'restore_pass_and_results_current': restore_ok}


def health_child(pid, run):
    try:
        children = Path(f'/proc/{pid}/task/{pid}/children').read_text().split()
    except OSError:
        return None
    for child in children:
        proc = process(child)
        if script_path(proc) == ROOT/'scripts/batfish_health.py' and '--query' in proc['argv'] and '--out' in proc['argv']:
            target = (proc['cwd']/proc['argv'][proc['argv'].index('--out')+1]).resolve()
            if target.is_relative_to(run) and target.relative_to(run).parts[0].startswith('health-'):
                return proc
    return None


def stop(run, timeout=900):
    status = inspect(run)
    if not status['runner_pids']:
        print(json.dumps(status, indent=2), flush=True)
        return status
    if len(status['runner_pids']) != 1 or status['source_drift']:
        raise RuntimeError('Ambiguous runner or source drift; no signal sent')
    pid = status['runner_pids'][0]
    identity = process(pid)['start']
    op = run/'operations'
    op.mkdir(exist_ok=True)
    request = op/f'pause-request-{time.time_ns()}.json'
    request.write_text(json.dumps({'pid': pid, 'start': identity, 'requested_at': status['at'],
        'policy': 'finish current trial, pause only at next health gate',
        'helper_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, indent=2)+'\n')
    print('WAITING: current trial will finish; keep both terminals open. No signal sent yet.', flush=True)
    while True:
        proc = process(pid)
        if not proc or proc['start'] != identity or proc['state'] == 'Z':
            break
        if health_child(pid, run) and not trials(run)[2]:
            # Freeze parent first, then recheck to close the health→generation race.
            os.kill(pid, signal.SIGSTOP)
            try:
                for _ in range(100):
                    current = process(pid)
                    if current and current['state'] in ('T', 't'):
                        break
                    time.sleep(.01)
                else:
                    raise RuntimeError('Could not confirm stopped state; no interrupt sent')
                if current['start'] == identity and health_child(pid, run) and not trials(run)[2]:
                    os.kill(pid, signal.SIGINT)
                    print('PAUSE: SIGINT at pre-trial health gate; waiting for lab restore.', flush=True)
                    break
            finally:
                os.kill(pid, signal.SIGCONT)
        time.sleep(.05)
    deadline = time.monotonic()+timeout
    while runners(run) and time.monotonic() < deadline:
        time.sleep(.25)
    result = inspect(run)
    (op/f'pause-result-{time.time_ns()}.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)
    if not result['safe_to_shutdown']:
        raise RuntimeError('Not confirmed safe; inspect status/restore before shutdown')
    return result


def resume_command(run, m):
    command = [str(ROOT/'runs/batfish-venv/bin/python'), str(ROOT/'scripts/run_benchmark.py'),
        '--split', m['split'], '--method', *m['methods'], '--case', *m['cases'],
        '--repeat', str(m['repeats']), '--input-mode', m['input_mode'],
        '--prompt-version', m.get('base_prompt_version',m['prompt_selection']['version']),
        '--context-window', str(m['settings']['options']['num_ctx']),
        '--output-budget', str(m['settings']['options']['num_predict']),
        '--reference-evidence', m['reference_evidence'], '--fault-evidence', m['fault_evidence'],
        '--out', str(run), '--resume']
    if m.get('task_recipe'):
        command.extend(['--task-recipe',m['task_recipe']])
    timeout = m['settings'].get('generation_timeout_seconds', m.get('timeouts_seconds', {}).get('generation'))
    if timeout is not None:
        if type(timeout) is not int or timeout <= 0:
            raise ValueError('Invalid frozen generation timeout')
        command.extend(['--generation-timeout', str(timeout)])
    return command


def resume(run):
    status = inspect(run)
    if not status['safe_to_shutdown']:
        raise RuntimeError('Resume blocked: running/incomplete/source drift/restore; see check')
    if status['completed'] == status['planned']:
        print('Already complete; no generation')
        return 0
    m = read(run/'manifest.json')
    op = run/'operations'
    op.mkdir(exist_ok=True)
    # The controller can run under system Python, but health checks import
    # PyBatfish and must use the experiment's pinned virtual environment.
    python = ROOT/'runs/batfish-venv/bin/python'
    if not python.is_file():
        raise RuntimeError('Pinned experiment Python is missing: '+str(python))
    preflight = op/f'python-preflight-{time.time_ns()}.json'
    probe = subprocess.run([str(python), '-c', 'import pybatfish, sys; print(sys.executable); print(pybatfish.__file__)'],
                           cwd=ROOT, capture_output=True, text=True, timeout=15)
    preflight.write_text(json.dumps({'interpreter': str(python), 'exit_code': probe.returncode,
                                    'stdout': probe.stdout, 'stderr': probe.stderr}, indent=2)+'\n')
    if probe.returncode:
        raise RuntimeError('Pinned Python cannot import pybatfish; no experiment started. See '+str(preflight))
    subprocess.run([str(python), str(ROOT/'scripts/ollama_local.py'), 'start'], cwd=ROOT, check=True, timeout=60)
    health = op/f'restart-health-{time.time_ns()}'
    result = subprocess.run([str(python), str(ROOT/'scripts/batfish_health.py'), '--start', '--out',
                            str(health)], cwd=ROOT, timeout=360)
    if result.returncode:
        raise RuntimeError('Batfish readiness failed in pinned Python; no experiment started. See '+str(health/'report.json'))
    command = resume_command(run, m)
    # First validate exact manifest without generation.
    subprocess.run([*command, '--manifest-only'], cwd=ROOT, check=True, timeout=60)
    logfile = op/f'resume-terminal-{time.time_ns()}.log'
    print('Resume log:', logfile, flush=True)
    with logfile.open('w') as log, subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1) as proc:
        for line in proc.stdout:
            print(line, end='', flush=True)
            log.write(line)
            log.flush()
        return proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'stop', 'resume'])
    parser.add_argument('--run', type=Path, default=ROOT/'runs/dev-v4-controlled-20261116')
    args = parser.parse_args()
    run = args.run.resolve()
    if os.geteuid() != 0:
        parser.error('Use sudo for all actions, including check, to inspect the root runner reliably')
    if args.action == 'check':
        result = inspect(run)
        print(json.dumps(result, indent=2))
        return 0 if result['safe_to_shutdown'] else 2
    if args.action == 'stop':
        stop(run)
        return 0
    return resume(run)


if __name__ == '__main__':
    raise SystemExit(main())
