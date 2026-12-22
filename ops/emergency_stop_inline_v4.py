"""Explicit emergency stop. Preserve inflight; never generate or retry.

Run with --check for a read-only status, or sudo ... --abort to stop this
project's exact v4 worker, acquire its lab lock, and restore using its code.
An interrupted generation remains inflight for audit; ordinary resume blocks.
"""
import argparse,json,os,signal,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import unified_dev_inline_v4 as runner
RUN=ROOT/'runs/unified-dev-inline-v4-20261205-01'


def workers():
    found=[]
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:
            args=(proc/'cmdline').read_bytes().split(b'\0')
            cwd=(proc/'cwd').resolve()
        except (OSError,PermissionError):continue
        if cwd==ROOT and len(args)>2 and Path(os.fsdecode(args[0])).name in ('python','python3','python3.12') and os.fsdecode(args[1]) in ('ops/unified_dev_inline_v4.py',str(ROOT/'ops/unified_dev_inline_v4.py')) and args[2] in (b'run',b'resume'):
            found.append(int(proc.name))
    return found


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--abort',action='store_true');parser.add_argument('--check',action='store_true')
    args=parser.parse_args();runner.OUT=RUN
    if args.abort:
        if os.geteuid()!=0:parser.error('--abort requires sudo')
        runner.checked(True)
        (RUN/'STOP').touch();pids=workers()
        if len(pids)>1:raise RuntimeError('Multiple exact workers; stop for review')
        audit=RUN/('emergency-stop-'+str(time.time_ns()));audit.mkdir()
        runner.save(audit/'state-before.json',runner.read(RUN/'state.json'))
        runner.save(audit/'action.json',{'reason':'user requests shutdown; explicit emergency stop','worker_pids':pids,'generation_retry':False})
        for pid in pids:os.kill(pid,signal.SIGKILL)
        # A vanished/zombie process has released flock; acquire is authoritative.
        for attempt in range(50):
            try:
                with runner.acquire(ROOT):
                    state=runner.read(RUN/'state.json')
                    runner.restore(audit,state)
                    runner.save(audit/'state-after.json',state)
                break
            except RuntimeError:
                if attempt==49:raise
                time.sleep(.1)
        print('Emergency restore evidence:',audit)
    state=runner.read(RUN/'state.json');locked=False
    try:
        with runner.acquire(ROOT):pass
    except RuntimeError:locked=True
    # Check Ollama worker too: disconnected generation may continue briefly.
    model_workers=[]
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:cmd=(proc/'cmdline').read_bytes().decode(errors='replace')
        except OSError:continue
        if str(ROOT/'runs/tools/ollama-0.40.16') in cmd and '/llama-server' in cmd:model_workers.append(int(proc.name))
    print(json.dumps({'active_exact_runners':workers(),'active_project_lock':locked,
        'restore':state['restore'],'inflight_preserved_for_audit':state.get('inflight'),
        'project_ollama_model_workers':model_workers,
        'lab_safe_to_shutdown':not locked and not workers() and state['restore']['status']=='pass',
        'resume_requires_audit':bool(state.get('inflight'))},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
