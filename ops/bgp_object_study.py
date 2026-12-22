"""Separate dev study for the fixed object controller. No primary writes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_hybrid_eval import dump, evaluate, load_case
from a1_intent_routing.bgp_object_controller import VERSION, repair_payload, terminal, candidate_identity
from a1_intent_routing.bgp_object_update import apply
from a1_intent_routing.bgp_plan import schema, unique_json, render, digest
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    temporary = path.with_suffix('.tmp')
    dump(temporary, value)
    temporary.replace(path)


def prepare(out):
    old = ROOT / 'runs/bgp-plan-study-20261120-02'
    definition = json.loads((old / 'definition.json').read_text())
    controls = definition['controls']
    sources = [p for p in (ROOT / 'src/a1_intent_routing').glob('*.py')]
    sources += [Path(__file__).resolve(), ROOT / 'prompts/bgp-plan-v1.txt',
                ROOT / 'scripts/lab.py', ROOT / 'scripts/six_lab.py',
                ROOT / 'scripts/batfish_health.py', ROOT / 'scripts/count_context.py',
                ROOT / 'configs/tokenizer.json', ROOT / 'configs/batfish.json',
                ROOT / 'labs/sixrouter/images.lock.json',
                ROOT / 'labs/triangle3/images.lock.json']
    requests = {}
    for cid in definition['case_ids']:
        public, topology, base, directory = load_case(ROOT, cid)
        sources += [p for p in directory.rglob('*') if p.is_file()]
        payload = {'model': definition['pilot_model'], 'options': definition['options'],
                   'stream': False, 'think': False, 'keep_alive': '30m', 'format': schema(base),
                   'messages': [{'role': 'system', 'content': (ROOT / 'prompts/bgp-plan-v1.txt').read_text()},
                                {'role': 'user', 'content': json.dumps({'public': public,
                                 'topology': json.loads((directory / public['topology']).read_text()),
                                 'base': base, 'output_schema': schema(base)}, ensure_ascii=False)}]}
        preflight = ContextGuard(ROOT).measure(payload)
        if not preflight['within_budget']:
            raise RuntimeError('Initial context does not fit: ' + cid)
        requests[cid] = {'payload': payload, 'preflight': preflight}
    for control in controls:
        sources += list(Path(control['configs']).glob('*.conf'))
    old_manifest = json.loads((old / 'manifest.json').read_text())
    manifest = {'version': VERSION, 'primary_updated': False, 'cases': list(requests),
                'methods': ['B1', 'A1', 'A2'], 'repeats': 3, 'trajectories': 18,
                'scope': 'BGP adapter only; not the complete 8-dev comparison',
                'max_repairs': 5, 'history': 2,
                'stop': 'pass/environment_error/semantic cycle/repair budget; no retry or imputation',
                'coverage': 'Environment errors stop both agents; no dynamic advisory schema',
                'controls': controls, 'model': old_manifest['model'], 'requests': requests,
                'files': {str(p.resolve().relative_to(ROOT)): sha(p) for p in sorted(set(sources))}}
    out.mkdir(parents=True, exist_ok=False)
    dump(out / 'manifest.json', manifest)
    (out / 'manifest.sha256').write_text(sha(out / 'manifest.json') + '\n')
    dump(out / 'state.json', {'trajectories': {}, 'controls': {}, 'calls_started': 0})
    print('Prepared 18 prospective BGP trajectories; zero generation. Calibrate before run.')


def checked(out):
    if sha(out / 'manifest.json') != (out / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Manifest changed after preparation')
    manifest = json.loads((out / 'manifest.json').read_text())
    for name, expected in manifest['files'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError('Frozen source changed: ' + name)
    return manifest


def run(out, calibrate, call_cap):
    manifest = checked(out)
    if os.geteuid() != 0:
        raise RuntimeError('Use the root launcher for lab stages')
    state_path = out / 'state.json'
    state = json.loads(state_path.read_text())
    if state.get('inflight'):
        raise RuntimeError('Interrupted step retained: audit inflight; no automatic retry')
    lock = acquire(ROOT)  # A rejected lock must never trigger restore.
    stop = out / 'STOP'
    session = out / ('session-' + str(time.time_ns()))
    session.mkdir()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *args: stop.touch())
    try:
        subprocess.run([sys.executable, str(ROOT / 'scripts/batfish_health.py'),
                        '--query', '--out', str(session / 'health')], check=True, timeout=180)
        if calibrate:
            for control in manifest['controls']:
                key = control['label']
                if key in state['controls']:
                    if not state['controls'][key]['calibrated']:
                        raise RuntimeError('Prior calibration failed; preserve result')
                    continue
                if stop.exists():
                    return
                state['inflight'] = 'control:' + key
                save(state_path, state)
                result = evaluate(ROOT, control['case_id'], control['configs'], session / key)
                state['controls'][key] = {'calibrated': result['status'] == control['expected'],
                                          'status': result['status'], 'result': str(session / key / 'result.json')}
                state.pop('inflight')
                save(state_path, state)
                if not state['controls'][key]['calibrated']:
                    raise RuntimeError('Calibration mismatch: ' + key)
            print('Calibration complete; no model calls.')
            return
        if len(state['controls']) != len(manifest['controls']) or not all(c['calibrated'] for c in state['controls'].values()):
            raise RuntimeError('Complete calibration before generation')
        client = OllamaClient()
        tags, _ = client.request('/api/tags')
        model = next(m for m in tags['models'] if m['name'] == manifest['model']['name'])
        if model['digest'] != manifest['model']['digest']:
            raise RuntimeError('Model digest drift')
        guard = ContextGuard(ROOT)
        calls = 0
        for cid in manifest['cases']:
            public, topology, base, directory = load_case(ROOT, cid)
            initial = manifest['requests'][cid]['payload']
            for repeat in range(manifest['repeats']):
                for method in manifest['methods']:
                    key = f'{cid}--{method}--{repeat}'
                    trajectory = state['trajectories'].setdefault(key, {'rounds': [], 'terminal': None})
                    if trajectory['terminal']:
                        continue
                    history = trajectory['rounds']
                    for index in range(len(history), 1 if method == 'B1' else 6):
                        if stop.exists() or calls >= call_cap:
                            return
                        payload = initial if index == 0 else repair_payload(initial, history, method, base)
                        preflight = guard.measure(payload)
                        if not preflight['within_budget']:
                            trajectory.update(terminal='context_budget', status='environment_error')
                            save(state_path, state)
                            break
                        rd = out / 'trajectories' / key / f'round-{index}'
                        rd.mkdir(parents=True, exist_ok=False)
                        dump(rd / 'payload.json', payload)
                        dump(rd / 'preflight.json', preflight)
                        state['inflight'] = str(rd)
                        state['calls_started'] += 1
                        save(state_path, state)
                        calls += 1
                        start = time.monotonic()
                        response, http = client.chat_once(payload, timeout=900, raw_path=rd / 'raw-response.json')
                        loaded, _ = client.request('/api/ps')
                        dump(rd / 'loaded-models.json', loaded)
                        active = next((m for m in loaded.get('models', []) if m.get('digest') == model['digest']), None)
                        if active is None or active.get('context_length') != initial['options']['num_ctx']:
                            raise RuntimeError('Loaded model/context drift; call retained')
                        content = response.get('message', {}).get('content', '')
                        plan = None
                        try:
                            raw = unique_json(content)
                            plan = raw if index == 0 else apply(history[-1]['plan'], raw, base)
                            configs = render(plan, base)
                        except (ValueError, TypeError, KeyError) as exc:
                            plan = None
                            result = {'status': 'fail', 'errors': [{'status': 'fail', 'tool': 'ir_validator',
                                      'property': 'raw_ir_or_update', 'observed': str(exc), 'expected': 'valid fixed output contract'}]}
                        else:
                            dump(rd / 'ir.json', plan)
                            target = rd / 'configs'
                            target.mkdir()
                            for name, text in configs.items():
                                (target / (name + '.conf')).write_text(text)
                            result = evaluate(ROOT, cid, target, rd / 'evaluation')
                        identity = candidate_identity(plan, content)
                        reason = terminal(method, index, result, identity, [r['candidate_hash'] for r in history])
                        metrics, unavailable = metric_snapshot(response)
                        record = {'index': index, 'content': content, 'plan': plan, 'evaluation': result,
                                  'candidate_hash': identity, 'messages_hash': digest(payload['messages']),
                                  'options_hash': digest(payload['options']), 'response_hash': sha(rd / 'raw-response.json'),
                                  'raw_contract_valid': plan is not None, 'metrics': metrics,
                                  'metrics_unavailable': unavailable, 'http_seconds': http,
                                  'generation_and_tools_seconds': time.monotonic() - start}
                        dump(rd / 'record.json', record)
                        history.append(record)
                        state.pop('inflight')
                        if reason:
                            trajectory.update(terminal=reason, status=result['status'])
                        save(state_path, state)
                        print(key, index, result['status'], reason, flush=True)
                        if reason:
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
        save(state_path, state)
        lock.close()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'calibrate', 'run', 'stop', 'resume', 'status'])
    parser.add_argument('--out', type=Path, default=ROOT / 'runs/bgp-object-study-20261122-01')
    parser.add_argument('--calls', type=int, default=2)
    args = parser.parse_args()
    out = args.out.resolve()
    if not 1 <= args.calls <= 2:
        raise ValueError('One session starts at most two calls')
    if args.action == 'prepare':
        prepare(out)
    elif args.action == 'stop':
        (out / 'STOP').touch()
        print('Stop requested; wait for current bounded step and restore.')
    elif args.action == 'status':
        print((out / 'state.json').read_text())
        state = json.loads((out / 'state.json').read_text())
        try:
            lock = acquire(ROOT)
        except RuntimeError:
            print('safe_to_power_off: False (lab runner active)')
        else:
            lock.close()
            print('safe_to_power_off:', not state.get('inflight') and state.get('restore', {}).get('status') == 'pass')
    elif args.action == 'check':
        checked(out)
        print('Frozen files verified; zero generation.')
    else:
        if args.action == 'resume':
            (out / 'STOP').unlink(missing_ok=True)
        run(out, args.action == 'calibrate', args.calls)


if __name__ == '__main__':
    main()
