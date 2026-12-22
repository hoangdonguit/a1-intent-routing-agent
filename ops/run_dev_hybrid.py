"""New 72-trajectory dev study. No primary writes; terminal sudo for calibration/run."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from jsonschema.exceptions import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts'), str(ROOT / 'ops')]
from a1_intent_routing import dev_hybrid as contract
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.recipes import recipe_request
from a1_intent_routing.bgp_plan import unique_json, digest
from a1_intent_routing.bgp_hybrid_eval import evaluate as bgp_evaluate
from a1_intent_routing.one_pass import parse_configs
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire
from finish_bgp_7b_pair import CorrectedGuard
import benchmark_evaluator
from benchmark_faults import mutate

OUT = ROOT / 'runs/dev-hybrid-20261124-02'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def cases():
    return [e for e in read(ROOT / 'data/benchmark/manifest.json')['entries'] if e['split'] == 'dev']


def initial(cid):
    settings = read(ROOT / 'configs/experiment-v2.json')
    settings['model']['tag'] = contract.MODEL
    settings['options'] = deepcopy(contract.OPTIONS)
    settings['keep_alive'] = '30m'
    public, topology, request, _ = recipe_request(ROOT, cid, 'dev', 'vietnamese', settings)
    request.update(model=contract.MODEL, options=deepcopy(contract.OPTIONS), keep_alive='30m', think=False)
    if public['task_group'] == 'ebgp_prefix':
        request['messages'][0]['content'] = contract.PROMPT
        request['format'] = contract.schema({n.name for n in topology.nodes if n.kind == 'router'})
    return request


def source_hashes():
    # Explicitly exclude generated clab runtime, raw logs, venvs and other studies.
    paths = list((ROOT / 'src/a1_intent_routing').glob('*.py'))
    paths += list((ROOT / 'scripts').glob('*.py'))
    paths += [Path(__file__), ROOT / 'ops/finish_bgp_7b_pair.py', ROOT / 'ops/compare_bgp_7b_objects.py']
    paths += [ROOT / 'ops/report_dev_hybrid.py', ROOT / 'ops/run_dev_hybrid.sh']
    paths += list((ROOT / 'tests').glob('test_dev_hybrid*.py'))
    paths += list((ROOT / 'prompts').glob('*.*')) + list((ROOT / 'configs').glob('*.json'))
    paths += list((ROOT / 'labs').glob('*/images.lock.json'))
    paths += list((ROOT / 'labs').glob('*/topology.clab.yml'))
    paths += [ROOT / 'data/benchmark/manifest.json']
    for entry in cases():
        paths += [p for p in (ROOT / entry['path']).rglob('*') if p.is_file()]
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths)) if p.is_file()}


def checked(frozen=False):
    plan = read(OUT / 'manifest.json')
    if sha(OUT / 'manifest.json') != (OUT / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Manifest changed')
    for name, expected in plan['files'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError('Frozen method/input changed: ' + name)
    for cid, expected in plan['initial_sha256'].items():
        if sha(OUT / 'initial' / (cid + '.json')) != expected:
            raise RuntimeError('Initial request changed')
    if frozen:
        record = read(OUT / 'freeze.json')
        if record['manifest_sha256'] != sha(OUT / 'manifest.json'):
            raise RuntimeError('Freeze mismatch')
        for name, expected in record['calibration_sha256'].items():
            if sha(Path(name)) != expected:
                raise RuntimeError('Calibration evidence changed')
    return plan


def prepare():
    if OUT.exists():
        raise RuntimeError('Preserve existing run; choose a new output')
    requests = {e['case_id']: initial(e['case_id']) for e in cases()}
    guard = CorrectedGuard()
    contexts = {cid: guard.measure(request) for cid, request in requests.items()}
    if not all(c['within_budget'] for c in contexts.values()):
        raise RuntimeError('Initial context overflow')
    OUT.mkdir(parents=True)
    (OUT / 'initial').mkdir()
    for cid, request in requests.items():
        save(OUT / 'initial' / (cid + '.json'), request)
    save(OUT / 'manifest.json', dict(version=contract.VERSION, scope='Vietnamese dev only; new composite method, not primary or evaluation',
         cases=cases(), methods=['B1', 'A1', 'A2'], repeats=3, trajectories=72, max_repairs=5,
         max_calls=312, model=contract.MODEL, model_digest=contract.MODEL_DIGEST, options=contract.OPTIONS,
         feedback='A1 literal FAIL; A2 at most8 unique findings plus eligible coverage witness',
         history='initial plus latest attempt only', stopping='pass, semantic recurrence, unknown environment, context, or budget',
         milestones='observed rounds only; absent rounds null', files=source_hashes(), initial_context=contexts,
         initial_sha256={cid: sha(OUT / 'initial' / (cid + '.json')) for cid in requests}))
    (OUT / 'manifest.sha256').write_text(sha(OUT / 'manifest.json') + '\n')
    save(OUT / 'state.json', dict(trajectories={}, calibration={}, restore={'status': 'not_run'}))
    print('Prepared72 trajectories; zero generation. Calibration/freeze required.')


def evaluate(cid, configs, out):
    if 'ebgp_prefix' in cid:
        return bgp_evaluate(ROOT, cid, configs, out)
    return benchmark_evaluator.evaluate(cid, 'dev', configs, out)


def restore(session, state):
    try:
        with (session / 'restore.log').open('x') as log:
            for script, action in [('six_lab.py', 'destroy'), ('lab.py', 'reset')]:
                subprocess.run([sys.executable, str(ROOT / 'scripts' / script), action],
                               stdout=log, stderr=subprocess.STDOUT, check=True, timeout=240)
        state['restore'] = {'status': 'pass', 'session': str(session)}
    except Exception as exc:
        state['restore'] = {'status': 'environment_error', 'error': str(exc)}
    save(OUT / 'state.json', state)


def calibration(state, limit):
    done = 0
    for entry in cases():
        cid = entry['case_id']
        directory = ROOT / entry['path']
        public = read(directory / 'public.json')
        for kind in ('reference', 'fault'):
            key = cid + '--' + kind
            if key in state['calibration']:
                continue
            if done >= limit or (OUT / 'STOP').exists():
                return
            target = OUT / 'calibration' / key
            target.mkdir(parents=True)
            if kind == 'reference':
                shutil.copytree(directory / 'reference', target / 'configs')
                fault = None
            else:
                fault = mutate(directory, public, target / 'configs')
            state['inflight'] = {'phase': 'calibration', 'key': key}
            save(OUT / 'state.json', state)
            result = evaluate(cid, target / 'configs', target / 'evaluation')
            detected = kind == 'reference' or any(
                c.get('status') == 'fail' and
                (c.get('property_id') == fault['property'] or c.get('property') == fault['property']) and
                (fault['device'] is None or c.get('device') == fault['device'])
                for r in result.get('reports', []) for c in r.get('checks', []))
            ok = result['status'] == ('pass' if kind == 'reference' else 'fail') and detected
            state['calibration'][key] = dict(status=result['status'], assertion_pass=ok,
                target=fault, result=str(target / 'evaluation/result.json'))
            state.pop('inflight')
            save(OUT / 'state.json', state)
            print(key, result['status'], 'control', ok, flush=True)
            done += 1
            if not ok:
                raise RuntimeError('Calibration failed; retained, no retry')


def freeze():
    checked()
    state = read(OUT / 'state.json')
    if state.get('inflight') or state['restore']['status'] != 'pass':
        raise RuntimeError('Require clean completed restore')
    if len(state['calibration']) != 16 or not all(r['assertion_pass'] for r in state['calibration'].values()):
        raise RuntimeError('Require all8 positive and8 targeted negative controls')
    if (OUT / 'freeze.json').exists():
        checked(True)
        return
    paths = [p for p in (OUT / 'calibration').rglob('*') if p.is_file()]
    save(OUT / 'freeze.json', dict(manifest_sha256=sha(OUT / 'manifest.json'),
         calibration_sha256={str(p): sha(p) for p in paths}, scope='dev-only operational freeze; no general superiority claim'))
    print('Method frozen after16 calibrated controls; zero model calls.')


def verify_model(client):
    version, _ = client.request('/api/version')
    tags, _ = client.request('/api/tags')
    model = next((m for m in tags['models'] if m['name'] == contract.MODEL), None)
    if version['version'] != '0.40.16' or not model or model['digest'].removeprefix('sha256:') != contract.MODEL_DIGEST:
        raise RuntimeError('Pinned service/model mismatch')


def trials(state, limit):
    client = OllamaClient()
    verify_model(client)
    guard = CorrectedGuard()
    calls = 0
    for entry in cases():
        cid = entry['case_id']
        public, _, topology, base = load_public(ROOT, cid, 'dev')
        bgp = public['task_group'] == 'ebgp_prefix'
        devices = set(base)
        for repeat in range(3):
            for method in ('B1', 'A1', 'A2'):
                key = f'{cid}--{method}--{repeat}'
                trajectory = state['trajectories'].setdefault(key, dict(records=[], terminal=None))
                if trajectory['terminal']:
                    continue
                while not trajectory['terminal']:
                    if calls >= limit or (OUT / 'STOP').exists():
                        return
                    records = trajectory['records']
                    index = len(records)
                    initial_request = read(OUT / 'initial' / (cid + '.json'))
                    parent = None
                    if records:
                        previous = Path(records[-1]['directory'])
                        parent = read(previous / 'ir.json') if (previous / 'ir.json').exists() else None
                        latest_text = read(previous / 'raw-response.json').get('message', {}).get('content', '')
                        payload = contract.repair_payload(initial_request, method, latest_text,
                                  read(previous / 'result.json'), parent, topology, bgp)
                    else:
                        payload = initial_request
                    measured = guard.measure(payload)
                    if not measured['within_budget']:
                        trajectory['terminal'] = 'context_overflow_before_call'
                        save(OUT / 'state.json', state)
                        return
                    target = OUT / 'trials' / key / ('round-' + str(index))
                    target.mkdir(parents=True, exist_ok=False)
                    save(target / 'payload.json', payload)
                    save(target / 'context.json', measured)
                    state['inflight'] = {'phase': 'generation', 'key': key, 'round': index, 'directory': str(target)}
                    save(OUT / 'state.json', state)
                    # A crash after this marker is audited, never regenerated silently.
                    response, seconds = client.chat_once(payload, 900, target / 'raw-response.json')
                    calls += 1
                    metrics, missing = metric_snapshot(response)
                    record = dict(round=index, directory=str(target), metrics=metrics, unavailable=missing,
                                  http_seconds=seconds, messages_hash=digest(payload['messages']),
                                  options_hash=digest(payload['options']), raw_hash=sha(target / 'raw-response.json'),
                                  raw_ir_schema_valid=None, rendered_syntax_status=None)
                    ps, _ = client.request('/api/ps')
                    save(target / 'loaded-model.json', ps)
                    loaded = next((m for m in ps.get('models', []) if m.get('digest', '').removeprefix('sha256:') == contract.MODEL_DIGEST), None)
                    if response.get('prompt_eval_count') != measured['prompt_tokens'] or not loaded or loaded.get('context_length') != contract.OPTIONS['num_ctx']:
                        raise RuntimeError('Token counter or loaded model/context mismatch; response retained')
                    plan = None
                    configs = None
                    try:
                        if response.get('done') is not True or response.get('done_reason') != 'stop':
                            raise ValueError('Incomplete model output')
                        if bgp:
                            wire = unique_json(response['message']['content'])
                            from jsonschema import Draft202012Validator
                            Draft202012Validator(contract.schema(devices, index > 0)).validate(wire)
                            record['raw_ir_schema_valid'] = True
                            save(target / 'wire.json', wire)
                            plan, configs = contract.materialize(wire, devices, base, parent, index > 0)
                            save(target / 'ir.json', plan)
                        else:
                            configs = parse_configs(response, devices)
                    except (ValueError, KeyError, TypeError, ValidationError) as exc:
                        if bgp and record['raw_ir_schema_valid'] is None:
                            record['raw_ir_schema_valid'] = False
                        result = dict(status='fail', reports=[], errors=[dict(tool='output_validator', property='output_contract', observed=str(exc))])
                    else:
                        (target / 'configs').mkdir()
                        for node, text in configs.items():
                            (target / 'configs' / (node + '.conf')).write_text(text)
                        tool_started = time.monotonic()
                        result = evaluate(cid, target / 'configs', target / 'evaluation')
                        record['tool_seconds'] = time.monotonic() - tool_started
                        record['candidate_hash'] = contract.candidate_hash(plan, configs)
                        record['rendered_syntax_status'] = next((r['status'] for r in result.get('reports', []) if r['tool'] == 'syntax_checker'), None)
                        if bgp and result['status'] == 'environment_error':
                            from a1_intent_routing.bgp_mixed_eligibility import eligibility
                            result['repairable_coverage'] = eligibility(result)['eligible']
                            from a1_intent_routing.bgp_origin_witness import build_witness
                            try:
                                build_witness(plan, topology, result)
                                result['repairable_coverage'] = True
                            except (ValueError, TypeError, KeyError):
                                pass
                    save(target / 'result.json', result)
                    repeated = record.get('candidate_hash') is not None and any(r.get('candidate_hash') == record['candidate_hash'] for r in records)
                    record.update(status=result['status'], repeated=repeated)
                    records.append(record)
                    trajectory['terminal'] = contract.continuation(method, index, result, repeated)
                    state.pop('inflight')
                    save(target / 'record.json', record)
                    save(OUT / 'state.json', state)
                    print(key, index, result['status'], trajectory['terminal'], flush=True)
                    if trajectory['terminal'] == 'tool_environment':
                        return


def status():
    state = read(OUT / 'state.json')
    active = False
    try:
        with acquire(ROOT):
            pass
    except RuntimeError:
        active = True
    terminal = sum(bool(t['terminal']) for t in state['trajectories'].values())
    print(json.dumps(dict(calibration=len(state['calibration']), terminal_trajectories=terminal,
         target_trajectories=72, calls_observed=sum(len(t['records']) for t in state['trajectories'].values()),
         active_project_lock=active, inflight=state.get('inflight'), restore=state['restore'],
         safe_to_power_off=not active and not state.get('inflight') and state['restore']['status'] == 'pass'), ensure_ascii=False, indent=2))


def main():
    global OUT
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'calibrate', 'freeze', 'run', 'resume', 'stop', 'status'])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--max-calls', type=int, default=2)
    parser.add_argument('--max-controls', type=int, default=16)
    args = parser.parse_args()
    OUT = args.out.resolve()
    if args.action == 'prepare':
        return prepare()
    if args.action == 'stop':
        (OUT / 'STOP').touch()
        print('Stop requested: finish current candidate and restore before exit.')
        return
    if args.action == 'status':
        return status()
    checked(args.action in ('run', 'resume'))
    if args.action == 'check':
        print('Source/input/request hashes verified; no model generation.')
        return
    if args.action == 'freeze':
        return freeze()
    if os.geteuid() != 0:
        raise RuntimeError('Dedicated lab requires terminal sudo')
    if not 1 <= args.max_calls <= 312 or not 1 <= args.max_controls <= 16:
        raise ValueError('Invalid declared session limit')
    with acquire(ROOT):
        state = read(OUT / 'state.json')
        if state.get('inflight'):
            raise RuntimeError('Interrupted operation retained: audit inflight before any resume; no automatic retry')
        if state['restore']['status'] == 'environment_error':
            raise RuntimeError('Previous restore failed: review before continuing')
        if args.action == 'resume':
            (OUT / 'STOP').unlink(missing_ok=True)
        session = OUT / ('session-' + str(time.time_ns()))
        session.mkdir()
        state['restore'] = {'status': 'pending', 'session': str(session)}
        save(OUT / 'state.json', state)
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *unused: (OUT / 'STOP').touch())
        try:
            subprocess.run([sys.executable, str(ROOT / 'scripts/batfish_health.py'), '--query', '--out', str(session / 'health')], check=True, timeout=180)
            if args.action == 'calibrate':
                calibration(state, args.max_controls)
            else:
                trials(state, args.max_calls)
        finally:
            restore(session, state)


if __name__ == '__main__':
    main()
