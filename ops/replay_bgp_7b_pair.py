"""Full-grader replay of changed, syntax-valid 7B decisions; zero generation."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import compare_bgp_7b_objects as pair
from finish_bgp_7b_pair import NEW
pair.OUT = NEW
from a1_intent_routing.bgp_hybrid_eval import dump, evaluate
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.bgp_mixed_eligibility import eligibility

OUT = ROOT / 'runs/bgp-object-7b-full-lab-20261122-01'


def prepare():
    source = pair.checked()
    summary = json.loads((pair.OUT / 'summary.json').read_text())
    if summary.get('error') or len(summary['records']) != 2:
        raise RuntimeError('Generation incomplete: preserve it and inspect before lab')
    entries, reused, skipped = [], [], []
    files = dict(source['files'])
    for row in summary['records']:
        directory = pair.OUT / row['method']
        if not row['raw_update_valid'] or row.get('rendered_syntax_status') != 'pass':
            skipped.append({'method': row['method'], 'reason': 'schema/syntax not pass'})
        elif row.get('exact_parent_equal'):
            reused.append({'method': row['method'], 'reason': 'exact unchanged parent; native failure already evidenced, no new lab claim'})
        else:
            entries.append({'method': row['method'], 'configs': str(directory / 'configs')})
        files.update({str(p.relative_to(ROOT)): pair.sha(p) for p in directory.rglob('*') if p.is_file()})
    files.update({str(p.relative_to(ROOT)): pair.sha(p) for p in [
        pair.OUT / 'plan.json', pair.OUT / 'summary.json', Path(__file__).resolve(),
        ROOT / 'scripts/lab.py', ROOT / 'scripts/six_lab.py']})
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'plan.json', {'version': 'bgp-7b-pair-full-grader-v1', 'case_id': source['case_id'],
          'entries': entries, 'unchanged_no_new_lab': reused, 'schema_syntax_rejected': skipped,
          'primary_updated': False, 'new_model_calls': 0, 'files': files})
    (OUT / 'plan.sha256').write_text(pair.sha(OUT / 'plan.json') + '\n')
    dump(OUT / 'state.json', {'completed': {}, 'restore': None})
    print('Prepared', len(entries), 'changed syntax-valid candidates; unchanged/rejected retained separately.')


def checked():
    if pair.sha(OUT / 'plan.json') != (OUT / 'plan.sha256').read_text().strip():
        raise RuntimeError('Replay plan changed')
    plan = json.loads((OUT / 'plan.json').read_text())
    for name, expected in plan['files'].items():
        if pair.sha(ROOT / name) != expected:
            raise RuntimeError('Replay source changed: ' + name)
    return plan


def run():
    plan = checked()
    state = json.loads((OUT / 'state.json').read_text())
    if state.get('inflight'):
        raise RuntimeError('Interrupted step requires audit; no automatic retry')
    if not plan['entries']:
        print('No changed syntax-valid candidate needs lab.')
        return
    if os.geteuid() != 0:
        raise RuntimeError('Root required for dedicated lab')
    with acquire(ROOT):
        session = OUT / ('session-' + str(time.time_ns()))
        session.mkdir()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *args: (OUT / 'STOP').touch())
        try:
            subprocess.run([sys.executable, str(ROOT / 'scripts/batfish_health.py'),
                            '--query', '--out', str(session / 'health')], check=True, timeout=180)
            for entry in plan['entries']:
                method = entry['method']
                if method in state['completed']:
                    continue
                if (OUT / 'STOP').exists():
                    break
                state['inflight'] = method
                dump(OUT / 'state.json', state)
                result = evaluate(ROOT, plan['case_id'], entry['configs'], session / method)
                state['completed'][method] = {'status': result['status'],
                    'result': str(session / method / 'result.json'),
                    'tools': {r['tool']: r['status'] for r in result.get('reports', [])},
                    'disagreements': result.get('disagreements', [])}
                state.pop('inflight')
                dump(OUT / 'state.json', state)
                print(method, json.dumps(state['completed'][method], ensure_ascii=False), flush=True)
                if result['status'] == 'environment_error' and not eligibility(result)['eligible']:
                    print('Stop: environment/coverage-only/disagreement requires review; result retained.')
                    break
        finally:
            try:
                with (session / 'restore.log').open('w') as log:
                    for script, action in [('six_lab.py', 'destroy'), ('lab.py', 'reset')]:
                        subprocess.run([sys.executable, str(ROOT / 'scripts' / script), action],
                                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=240)
                state['restore'] = {'status': 'pass', 'session': str(session)}
            except Exception as exc:
                state['restore'] = {'status': 'environment_error', 'error': str(exc)}
            dump(OUT / 'state.json', state)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'stop', 'resume', 'status'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'check':
        checked()
        print('Replay sources verified; no generation.')
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
    elif args.action == 'status':
        print((OUT / 'state.json').read_text())
    else:
        if args.action == 'resume':
            (OUT / 'STOP').unlink(missing_ok=True)
        run()


if __name__ == '__main__':
    main()
