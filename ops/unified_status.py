"""Concise read-only progress, including soft-stop wait time and safe shutdown."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.run_lock import acquire

def main():
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('run',type=Path);args=parser.parse_args()
    run=args.run.resolve();state=json.loads((run/'state.json').read_text());manifest=json.loads((run/'manifest.json').read_text())
    flight=state.get('inflight');active=False
    try:
        with acquire(ROOT):pass
    except RuntimeError:active=True
    current=None
    if isinstance(flight,dict):
        directory=Path(flight['directory']);payload=directory/'payload.json'
        stream=directory/'stream-progress.json'
        current=dict(flight,stream_progress=json.loads(stream.read_text()) if stream.exists() else None,elapsed_since_payload_seconds=round(time.time()-payload.stat().st_mtime) if payload.exists() else None,
            raw_response_saved=(directory/'raw-response.json').exists())
    calls=sum(len(t['records']) for t in state['trajectories'].values())
    print(json.dumps({'planned':manifest['trajectories'],'completed':sum(bool(t['terminal']) for t in state['trajectories'].values()),
        'calls_saved':calls,'current':current,'stop_requested':(run/'STOP').exists(),'active_project_lock':active,
        'restore':state['restore'],'safe_to_power_off':not active and not flight and state['restore']['status']=='pass',
        'stop_semantics':'finish current model/tool call, then restore; stop is not immediate cancellation'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
