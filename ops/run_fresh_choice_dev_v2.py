"""Fresh-choice v2: v1 flow plus a repeated-request guard and undefined-ID detail.

Additive copy of ops/run_fresh_choice_dev.py (its hashes are locked by the closed
v1 campaign). Differences: own output/manifest, prompts chosen from the offline v2
preparation (--prep, --arm), A2 names undefined policy IDs, and a repair request
whose messages_sha256 already occurred in the same trajectory stops the trajectory
as `stagnated` without a model call (same rule for A1 and A2, independent of the
total budget). Default run is the full campaign (all selected cases; ceiling 39 calls per case),
resumable at record boundaries; no primary writes. Not launched by preparation.
"""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import prepare_fresh_choice_dev_v2 as prep
import fresh_bgp_dev as bgp
import benchmark_evaluator
from benchmark_faults import mutate
from a1_intent_routing import fresh_choice_controller as flow
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing import bgp_fresh_choice as contract
from a1_intent_routing import bgp_patch_acceptance as admission
from a1_intent_routing import bgp_object_transaction as atomic
from a1_intent_routing.bgp_plan import PlanError, unique_json
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.bgp_public_prefix_requirements import build
from a1_intent_routing.dev_hybrid import feedback as existing_feedback
from a1_intent_routing.one_pass import parse_configs
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.run_lock import acquire
from finish_bgp_7b_pair import CorrectedGuard

OUT = ROOT / 'runs/fresh-choice-dev-v2-20261208-01'
read, save, sha = bgp.read, bgp.save, bgp.sha
METHODS = ('B1', 'A1', 'A2')


def selected(groups=None):
    """Cases whose trajectories are generated; calibration controls still cover all eight."""
    return [e for e in entries() if not groups or e['task_group'] in groups]


def entries():
    return [e for e in read(ROOT / 'data/benchmark/manifest.json')['entries'] if e['split'] == 'dev']


def check(out, frozen=False):
    manifest = read(out / 'manifest.json')
    if sha(out / 'manifest.json') != (out / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Manifest drift')
    for path, expected in manifest['files'].items():
        if sha(Path(path)) != expected:
            raise RuntimeError('Frozen source/input drift: ' + path)
    if frozen:
        frozen_value = read(out / 'freeze.json')
        if frozen_value['manifest_sha256'] != sha(out / 'manifest.json'):
            raise RuntimeError('Method not calibrated/frozen')
        for path, expected in frozen_value['files'].items():
            if sha(path) != expected:
                raise RuntimeError('Calibration drift: ' + path)
    return manifest


def prepare(out, prep_dir, arm, groups=None):
    if out.exists():
        raise RuntimeError('Preserve existing run; choose another --out')
    cases = selected(groups)
    if not cases:
        raise RuntimeError('No case selected')
    prepared = read(prep_dir / 'manifest.json')
    if arm not in prepared['ablation']['arms']:
        raise RuntimeError('Unknown arm: ' + arm)
    prep.ARMS.update(prepared['ablation']['arms'])  # prompts come from the sealed prep, not defaults
    prep.check(prep_dir)
    out.mkdir(parents=True)
    shutil.copytree(prep_dir / ('initial-' + arm), out / 'initial')
    # Explicit immutable code/input inventory; exclude raw runtime and other runs.
    paths = list((ROOT / 'src/a1_intent_routing').glob('*.py'))
    paths += list((ROOT / 'scripts').glob('*.py'))
    paths += list((ROOT / 'ops').glob('*.py'))
    paths += [Path(__file__), ROOT / 'ops/prepare_fresh_choice_dev_v2.py', ROOT / 'ops/fresh_bgp_dev.py',
              ROOT / 'ops/patch_contract_study.py', ROOT / 'ops/finish_bgp_7b_pair.py']
    paths += list((ROOT / 'tests').glob('test_*fresh_choice*.py'))
    paths += list((ROOT / 'prompts').glob('*.txt')) + [ROOT / 'prompts/variants.json']
    paths += list((ROOT / 'configs').glob('*.json'))
    paths += list((ROOT / 'labs').glob('*/images.lock.json')) + list((ROOT / 'labs').glob('*/topology.clab.yml'))
    paths += [ROOT / 'data/benchmark/manifest.json', prep_dir / 'manifest.json'] + list((out / 'initial').glob('*.json'))
    for entry in entries():
        directory = ROOT / entry['path']
        public = read(directory / 'public.json')
        paths += [p for p in directory.rglob('*') if p.is_file()]
        paths.append((directory / public['topology']).resolve())
    value = {'version': v2.VERSION, 'initial_contract': contract.VERSION,
             'scope': 'structured eight-dev comparison; not primary or Vietnamese end-to-end',
             'commitment_scope': v2.commitment_scope(prep.MODEL, prep.OPTIONS['num_ctx']),
             'arm': arm, 'frr_prompt': prepared['ablation']['arms'][arm], 'ablated_groups': list(prep.GROUPS),
             'bgp_prompt': v2.BGP_PROMPT,
             'prep': {'path': str(prep_dir), 'manifest_sha256': sha(prep_dir / 'manifest.json'),
                      'parent_campaign': prepared['parent_campaign']},
             'model': prep.MODEL, 'model_digest': prep.DIGEST, 'options': prep.OPTIONS,
             'cases': cases, 'generated_groups': sorted({e['task_group'] for e in cases}),
             'methods': list(METHODS), 'repeats': 3, 'max_repairs': 5,
             'trajectories': len(cases) * 9, 'max_calls': len(cases) * 39,  # per case: 3 B1 calls + 6 agent trajectories x 6 generations
             'control_reference': {'campaign': 'fresh-choice-dev-20261207-01', 'frr_prompt': 'frr-system-v1',
                                   'note': 'OSPF/path control = closed v1 results (same model digest, options, input mode, '
                                           'temperature 0, seed 539); not rerun, historical pairing only'},
             'unselected_groups_note': 'groups not generated here keep their closed-campaign results; no rerun',
             'feedback': 'A1 literal FAIL only; A2 existing Control findings, <=8, plus rejected-attempt summary '
                         'with undefined/declared policy IDs when a binding was undefined',
             'repair_guard': 'repeated repair request messages_sha256 in the same trajectory -> stagnated, no model call',
             'parent_rule': 'fresh valid own IR bootstraps; atomic-v2, verified target progress and no regression required for promotion',
             'stopping': 'pass, budget, no-op/cycle, repeated request, mandatory E/disagreement, context or operator stop',
             'interruption': 'call consumed as E; explicit recover, preserve parent, terminal trajectory, no retry',
             'selection_rule': 'dev only; no version selection by the 24 evaluation cases',
             'primary_changed': False, 'grader_changed': False,
             'files': {str(p.resolve()): sha(p) for p in sorted(set(paths)) if p.is_file()}}
    save(out / 'manifest.json', value)
    (out / 'manifest.sha256').write_text(sha(out / 'manifest.json') + '\n')
    save(out / 'state.json', {'calls_started': 0, 'trajectories': {}, 'calibration': {},
                              'restore': {'status': 'not_run'}, 'planned': len(cases) * 9})
    print('Prepared ' + str(len(cases) * 9) + ' trajectories (arm ' + arm + '); zero generation. Calibration/freeze required.')


def evaluate(cid, configs, directory):
    if 'ebgp_prefix' in cid:
        return bgp.evaluate(ROOT, cid, configs, directory)
    return benchmark_evaluator.evaluate(cid, 'dev', configs, directory)


def clean(path):
    with path.open('x') as stream:
        for script in ('six_lab.py', 'lab.py'):
            subprocess.run([sys.executable, str(ROOT / 'scripts' / script), 'destroy'],
                           stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=240)


def freeze(out, state):
    if len(state['calibration']) != 16 or not all(c['assertion_pass'] for c in state['calibration'].values()):
        raise RuntimeError('Need eight positive and eight detected targeted controls')
    reused_before_launch = (state['restore']['status'] == 'not_run' and state['calls_started'] == 0
                            and state.get('calibration_reuse') is not None)
    if state.get('inflight') or (state['restore']['status'] != 'pass' and not reused_before_launch):
        raise RuntimeError('Require completed clean restore or verified pre-launch reuse')
    if (out / 'freeze.json').exists():
        check(out, True)
        return
    paths = [p for p in (out / 'calibration').rglob('*') if p.is_file()]
    files = {str(p): sha(p) for p in paths}
    if state.get('calibration_reuse'):
        reuse = read(state['calibration_reuse'])
        files.update(reuse['verified_files'])
        files[state['calibration_reuse']] = sha(state['calibration_reuse'])
    save(out / 'freeze.json', {'manifest_sha256': sha(out / 'manifest.json'),
                              'files': files, 'current_operational_health_required': True})



def reuse_calibration(out):
    check(out)
    # Only offline, under the same project lock; never edits historical artifacts.
    with acquire(ROOT):
        state = read(out / 'state.json')
        if state['calls_started'] or state.get('inflight') or state['calibration']:
            raise RuntimeError('Reuse only before calibration/generation starts')
        historical = ROOT / 'runs/dev-hybrid-20261124-02'
        manifest_path = historical / 'manifest.json'
        old = read(manifest_path); frozen = read(historical / 'freeze.json')
        if sha(manifest_path) != (historical / 'manifest.sha256').read_text().strip() or frozen['manifest_sha256'] != sha(manifest_path):
            raise RuntimeError('Historical manifest not sealed')
        files = {str((ROOT / name).resolve()): expected for name, expected in old['files'].items()}
        files.update(frozen['calibration_sha256'])
        files[str(manifest_path)] = sha(manifest_path)
        files[str(historical / 'freeze.json')] = sha(historical / 'freeze.json')
        for path, expected in files.items():
            if sha(path) != expected:
                raise RuntimeError('Historical calibration incompatible/drift: ' + path)
        old_state = read(historical / 'state.json')
        if old_state.get('inflight') or old_state['restore']['status'] != 'pass':
            raise RuntimeError('Historical campaign lacks final restore')
        reused = {}
        for entry in entries():
            cid = entry['case_id']; directory = ROOT / entry['path']
            for kind in ('reference', 'fault'):
                key = cid + '--' + kind
                control = out / 'calibration' / key
                control.mkdir(parents=True)
                if kind == 'reference':
                    shutil.copytree(directory / 'reference', control / 'configs'); fault = None
                else:
                    fault = mutate(directory, read(directory / 'public.json'), control / 'configs')
                previous = old_state['calibration'][key]
                result_path = Path(previous['result'])
                if str(result_path) not in frozen['calibration_sha256']:
                    raise RuntimeError('Unsealed historical result')
                result = read(result_path)
                native_configs = historical / 'calibration' / key / 'configs'
                expected = {p.name: p.read_bytes() for p in (control / 'configs').glob('*.conf')}
                observed = {p.name: p.read_bytes() for p in native_configs.glob('*.conf')}
                if expected != observed:
                    raise RuntimeError('Control config mismatch: ' + key)
                detected = kind == 'reference' or any(
                    c.get('status') == 'fail' and c.get('property') == fault['property'] and
                    (fault['device'] is None or c.get('device') == fault['device'])
                    for report in result.get('reports', []) for c in report.get('checks', []))
                ok = result['status'] == ('pass' if kind == 'reference' else 'fail') and detected
                if not ok:
                    raise RuntimeError('Historical target assertion not demonstrated: ' + key)
                reused[key] = {'status': result['status'], 'assertion_pass': True, 'target': fault,
                               'result': str(result_path), 'reused_from': str(historical)}
                save(control / 'reuse.json', reused[key])
        receipt = out / 'calibration-reuse.json'
        save(receipt, {'version': 'exact-sealed-calibration-reuse-v1', 'entries': reused,
                       'verified_files': files, 'lab_deploys': 0, 'model_calls': 0,
                       'scope': 'same grader/control configs and sealed evidence; current health not inferred'})
        state['calibration'] = reused; state['calibration_reuse'] = str(receipt)
        save(out / 'state.json', state); freeze(out, state)
        print('Reused 16 exact sealed controls; frozen. Zero new deploys/calls; startup health still required.')


def calibrate(out, state):
    for entry in entries():
        cid = entry['case_id']
        directory = ROOT / entry['path']
        for kind in ('reference', 'fault'):
            key = cid + '--' + kind
            if key in state['calibration']:
                if not state['calibration'][key]['assertion_pass']:
                    raise RuntimeError('Retained failed calibration; no hidden retry')
                continue
            if (out / 'STOP').exists():
                return
            d = out / 'calibration' / key
            d.mkdir(parents=True)
            if kind == 'reference':
                shutil.copytree(directory / 'reference', d / 'configs')
                fault = None
            else:
                fault = mutate(directory, read(directory / 'public.json'), d / 'configs')
            state['inflight'] = {'phase': 'calibration', 'key': key, 'directory': str(d)}
            save(out / 'state.json', state)
            result = evaluate(cid, d / 'configs', d / 'evaluation')
            detected = kind == 'reference' or any(
                c.get('status') == 'fail' and c.get('property') == fault['property'] and
                (fault['device'] is None or c.get('device') == fault['device'])
                for r in result.get('reports', []) for c in r.get('checks', []))
            ok = result['status'] == ('pass' if kind == 'reference' else 'fail') and detected
            state['calibration'][key] = {'status': result['status'], 'assertion_pass': ok,
                                        'target': fault, 'result': str(d / 'evaluation/result.json')}
            state.pop('inflight')
            save(out / 'state.json', state)
            print(key, result['status'], 'control', ok, flush=True)
            if not ok:
                raise RuntimeError('Calibration failed; results retained')


def summarize(out, state, persist=True):
    groups = []
    for group in ('static', 'ospf', 'ebgp_prefix', 'path_regression'):
        for method in METHODS:
            trials = [t for t in state['trajectories'].values()
                      if t['task_group'] == group and t['method'] == method and t.get('terminal')]
            counts = {status: sum(t.get('status') == status for t in trials)
                      for status in ('pass', 'fail', 'environment_error')}
            groups.append({'task_group': group, 'method': method, 'denominator': len(trials),
                           'counts': counts, 'repairs_observed': sum(max(0, len(t['records'])-1) for t in trials)})
    records = [r for t in state['trajectories'].values() for r in t['records']]
    costs = {}
    for field in ('input_tokens', 'output_tokens'):
        known = [r['metrics'][field] for r in records if isinstance(r.get('metrics'), dict) and isinstance(r['metrics'].get(field), (int, float))]
        costs[field] = {'observed_total': sum(known) if known else None, 'known_calls': len(known), 'unavailable_calls': len(records)-len(known)}
    value = {'version': v2.VERSION, 'planned': state.get('planned', 72), 'tokens': costs,
             'guard_stops': sum(bool(t.get('guard_stop')) for t in state['trajectories'].values()),
             'completed': sum(bool(t.get('terminal')) for t in state['trajectories'].values()),
             'calls_started': state['calls_started'], 'groups': groups,
             'restore': state['restore'], 'inflight': state.get('inflight'), 'primary_changed': False}
    if persist:
        save(out / 'summary.json', value)
    return value


def model_check(client, manifest):
    version, _ = client.request('/api/version')
    tags, _ = client.request('/api/tags')
    if version.get('version') != '0.40.16' or not any(
            m['name'] == manifest['model'] and m['digest'].removeprefix('sha256:') == manifest['model_digest']
            for m in tags.get('models', [])):
        raise RuntimeError('Pinned model/service mismatch')


def next_payload(initial, trial, public, topology, base):
    method = trial['method']
    if not trial['records']:
        return deepcopy(initial), None, None, None
    previous = Path(trial['records'][-1]['directory'])
    last = read(previous / 'raw-response.json').get('message', {}).get('content', '')
    result = read(previous / 'result.json')
    if public['task_group'] == 'ebgp_prefix':
        parent, frame = flow.load_checkpoint(trial['parent']) if trial.get('parent') else (None, None)
        rejection = trial['records'][-1].get('rejection')
        if method == 'A2':  # A1 never receives detail; flow.payload also ignores it for A1.
            rejection = v2.enrich_rejection(rejection, last)
        payload, binding = flow.payload(initial, method, last, result, parent, frame,
                                        trial['key'], rejection)
        return payload, binding, parent, frame
    payload = deepcopy(initial)
    payload['messages'] += [{'role': 'assistant', 'content': last},
                            {'role': 'user', 'content': existing_feedback(method, result)}]
    return payload, None, None, None


def attempt(out, trial, state, client, manifest, guard):
    cid = trial['case_id']; index = len(trial['records'])
    public, _, topology, base = load_public(ROOT, cid, 'dev')
    initial = read(out / 'initial' / (cid + '.json'))
    payload, binding, parent, before = next_payload(initial, trial, public, topology, base)
    request_sha = v2.request_hash(payload)
    repeat = v2.repeated_request(trial, request_sha) if index else None
    if repeat:
        # Identical request would reproduce the same deterministic output: spend no call.
        d = out / 'trials' / trial['key'] / ('round-' + str(index)); d.mkdir(parents=True)
        event = {'reason': 'repeated_request', 'model_call': False, 'round_not_sent': index,
                 'first_sent_round': repeat['round'], 'messages_sha256': request_sha,
                 'method': trial['method'], 'calls_started': state['calls_started']}
        save(d / 'guard-stop.json', event)
        trial.update(terminal='stagnated', guard_stop=event)
        trial.setdefault('status', 'fail')
        save(out / 'state.json', state); summarize(out, state)
        print(trial['key'], index, 'guard_stop repeated_request round', repeat['round'], flush=True)
        return False
    context = guard.measure(payload)
    if not context['within_budget']:
        trial.update(terminal='context_blocked', status='environment_error')
        return False
    d = out / 'trials' / trial['key'] / ('round-' + str(index))
    d.mkdir(parents=True)
    save(d / 'payload.json', payload); save(d / 'context.json', context)
    if parent is not None:
        save(d / 'parent-ir.json', parent); save(d / 'parent-frame.json', before)
        save(d / 'binding.json', binding)
    state['calls_started'] += 1
    state['inflight'] = {'phase': 'generation', 'key': trial['key'], 'round': index,
                         'directory': str(d), 'parent_sha256': admission.ir_hash(parent) if parent else None}
    save(out / 'state.json', state)
    row = {'round': index, 'directory': str(d), 'promote': False,
           'parent_before_sha256': admission.ir_hash(parent) if parent else None,
           'metrics': None, 'metrics_unavailable': 'no completed model response',
           'network_checks_run': False, 'raw_output_schema_valid': False,
           'raw_ir_schema_valid': False if public['task_group'] == 'ebgp_prefix' and parent is None else None,
           'messages_sha256': request_sha,
           'options_sha256': admission.ir_hash(payload['options'])}
    started = time.monotonic(); phase = 'generation'
    try:
        response, seconds = client.chat_once(payload, 1800, d / 'raw-response.json')
        metrics, unavailable = metric_snapshot(response)
        row.update(metrics=metrics, metrics_unavailable=unavailable, http_seconds=seconds)
        loaded, _ = client.request('/api/ps'); save(d / 'loaded-model.json', loaded)
        if response.get('prompt_eval_count') != context['prompt_tokens'] or not any(
                m.get('digest', '').removeprefix('sha256:') == manifest['model_digest'] and
                m.get('context_length') == manifest['options']['num_ctx'] for m in loaded.get('models', [])):
            raise RuntimeError('Tokenizer/model/context mismatch')
        if response.get('done') is not True or response.get('done_reason') != 'stop':
            raise PlanError('Incomplete output')
        phase = 'output'
        wire = unique_json(response['message']['content']); save(d / 'wire.json', wire)
        Draft202012Validator(payload['format']).validate(wire)
        row['raw_output_schema_valid'] = True
        row['raw_response_sha256'] = sha(d / 'raw-response.json')
        row['raw_ir_schema_valid'] = True if public['task_group'] == 'ebgp_prefix' and parent is None else None
        candidate = None; early = None
        if public['task_group'] == 'ebgp_prefix':
            if parent is None:
                prefixes = {p['host']: p['prefix'] for p in build(public, topology)['prefix_requirements']}
                candidate = flow.parse_initial(response, prefixes, base)
            else:
                patch = wire; save(d / 'patch.json', patch)
                candidate, early = admission.propose(parent, patch, binding, trial['seen'])
            save(d / 'candidate-ir.json', candidate)
            row['candidate_sha256'] = admission.ir_hash(candidate)
            if early:
                row.update(status='fail', reason=early['reason'], rejection=early)
                result = bgp.failure('fail', early['reason'], 'output_validator', early['reason'])
                trial['terminal'] = 'stagnated'
            else:
                trial['seen'].append(admission.ir_hash(candidate))
                phase = 'verification'; tool_start = time.monotonic()
                result, after = bgp.grade(cid, candidate, d)
                row['tool_seconds'] = time.monotonic() - tool_start
                save(d / 'frame-original.json', after)
                row.update(status=result['status'], network_checks_run=any(r.get('tool') in ('lab_ping_tester', 'batfish_verifier') for r in result.get('reports', [])))
                if parent is None:
                    save(d / 'frame.json', after)
                    trial['parent'] = flow.checkpoint(d / 'candidate-ir.json', d / 'frame.json', candidate, after)
                    row.update(promote=True, reason='fresh_valid_parent_bootstrap')
                    full = after['full_pass']
                else:
                    phase = 'admission'
                    after, decision = flow.admit(before, after)
                    save(d / 'frame.json', after); save(d / 'admission.json', decision)
                    row.update(reason=decision['reason'], promote=decision['promote'], rejection={k: decision[k] for k in ('reason', 'regressions', 'target_progress') if k in decision} if not decision['promote'] else None)
                    if decision['promote']:
                        trial['parent'] = flow.checkpoint(d / 'candidate-ir.json', d / 'frame.json', candidate, after)
                    full = decision['full_pass'] and result['status'] == 'pass'
                if full:
                    trial.update(terminal='initial_pass' if index == 0 else 'repaired_pass', status='pass')
                elif result['status'] == 'environment_error' or (row['reason'] == 'insufficient_evidence' and result['status'] != 'fail'):  # definitive tool fail = candidate fail, not unknown E
                    trial.update(terminal='mandatory_evidence_blocked', status='environment_error')
        else:
            configs = parse_configs(response, base)
            h = admission.ir_hash(configs)
            row['candidate_sha256'] = h
            if h in trial['seen']:
                result = bgp.failure('fail', 'cycle', 'output_validator', 'Repeated candidate')
                trial['terminal'] = 'stagnated'
            else:
                trial['seen'].append(h); (d / 'configs').mkdir()
                for node, text in configs.items():
                    (d / 'configs' / (node + '.conf')).write_text(text)
                phase = 'verification'; tool_start = time.monotonic()
                result = evaluate(cid, d / 'configs', d / 'evaluation')
                row.update(tool_seconds=time.monotonic()-tool_start, network_checks_run=any(r.get('tool') in ('lab_ping_tester', 'batfish_verifier') for r in result.get('reports', [])))
            row.update(status=result['status'], reason=result.get('gate', result['status']))
            if result['status'] in ('pass', 'environment_error'):
                trial.update(terminal=('initial_pass' if index == 0 else 'repaired_pass') if result['status'] == 'pass' else 'mandatory_evidence_blocked', status=result['status'])
        save(d / 'result.json', result)
    except (PlanError, ValueError, KeyError, TypeError, ValidationError) as exc:
        if phase == 'output':
            result = bgp.failure('fail', 'output_contract', 'output_validator', str(exc), getattr(exc, 'path', '$'))
            row.update(status='fail', reason='codec_rejected', error=str(exc))
            row['rejection'] = {'reason': 'codec_rejected', 'error': str(exc)}
        else:
            result = bgp.failure('environment_error', phase, 'execution_environment', str(exc))
            row.update(status='environment_error', reason='operation_blocked', error=str(exc))
            trial.update(terminal='operation_blocked', status='environment_error')
        save(d / 'result.json', result)
    except Exception as exc:
        result = bgp.failure('environment_error', 'execution_environment', 'execution_environment', str(exc))
        row.update(status='environment_error', reason='operation_blocked', error=str(exc))
        trial.update(terminal='operation_blocked', status='environment_error')
        save(d / 'result.json', result)
    row['rendered_frr_syntax_status'] = next((r['status'] for r in result.get('reports', []) if r['tool'] == 'syntax_checker'), None)
    row['tool_statuses'] = {r['tool']: r['status'] for r in result.get('reports', [])}
    row.update(elapsed_seconds=time.monotonic()-started,
               parent_after_sha256=trial.get('parent', {}).get('ir_sha256'))
    save(d / 'record.json', row); trial['records'].append(row)
    if not trial.get('terminal'):
        if trial['method'] == 'B1':
            trial['terminal'] = 'one_pass_complete'
        elif index == 5:
            trial['terminal'] = 'repair_budget_exhausted'
    trial.setdefault('status', row['status'])
    # Nonterminal status tracks the accepted parent, never a rejected proposal.
    if trial.get('parent') and trial.get('status') != 'pass':
        _, f = flow.load_checkpoint(trial['parent'])
        if trial.get('status') != 'environment_error':
            trial['status'] = f['grader_status']
    state.pop('inflight')
    save(out / 'state.json', state); summarize(out, state)
    print(trial['key'], index, row['status'], row['reason'], 'promote', row['promote'], flush=True)
    return True


def run_trials(out, state, manifest, limit):
    client = StreamingClient(stop_file=out / 'STOP')
    model_check(client, manifest); guard = CorrectedGuard(); called = 0
    for entry in manifest['cases']:
        for repeat in range(3):
            for method in METHODS:
                key = f"{entry['case_id']}--{method}--{repeat}"
                trial = state['trajectories'].setdefault(key, {
                    'key': key, 'case_id': entry['case_id'], 'task_group': entry['task_group'],
                    'method': method, 'repeat': repeat, 'records': [], 'seen': [], 'terminal': None})
                if not trial.get('terminal') and not trial['records'] and not (out / 'STOP').exists() and called < limit:
                    clean(out / ('trajectory-clean-' + key + '-' + str(time.time_ns()) + '.log'))
                while not trial.get('terminal'):
                    if (out / 'STOP').exists() or called >= limit:
                        return
                    if state['calls_started'] >= manifest['max_calls']:
                        raise RuntimeError('Hard campaign generation ceiling reached')
                    check(out, True)
                    if attempt(out, trial, state, client, manifest, guard):
                        called += 1
                    save(out / 'state.json', state)
                    if trial.get('terminal') in ('operation_blocked', 'mandatory_evidence_blocked'):
                        return  # Stop for evidence review, never bypass an unknown E.


def execute(out, action, limit):
    manifest = check(out, action != 'calibrate')
    if os.geteuid() != 0:
        raise RuntimeError('Run in Terminal with sudo for lab')
    with acquire(ROOT):
        state = read(out / 'state.json')
        if state.get('inflight'):
            raise RuntimeError('Interrupted attempt retained: use recover, not a hidden retry')
        if state['restore']['status'] in ('pending', 'environment_error'):
            raise RuntimeError('Restore required: use recover')
        (out / 'STOP').unlink(missing_ok=True)
        session = out / ('session-' + str(time.time_ns())); session.mkdir()
        state['restore'] = {'status': 'pending', 'session': str(session)}; save(out / 'state.json', state)
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *unused: (out / 'STOP').touch())
        try:
            subprocess.run([sys.executable, str(ROOT / 'scripts/batfish_health.py'), '--query', '--out', str(session / 'health')], check=True, timeout=180)
            clean(session / 'clean.log')
            if action == 'calibrate':
                calibrate(out, state)
            else:
                run_trials(out, state, manifest, limit)
        finally:
            try:
                clean(session / 'restore.log')
                state['restore'] = {'status': 'pass', 'session': str(session), 'scope': 'project labs stopped'}
            except Exception as exc:
                state['restore'] = {'status': 'environment_error', 'session': str(session), 'error': str(exc)}
            save(out / 'state.json', state); summarize(out, state)
        if state['restore']['status'] != 'pass':
            raise RuntimeError('Restore failed; see summary')
        if action == 'calibrate' and len(state['calibration']) == 16:
            freeze(out, state)
            print('16 controls passed; method frozen. No model calls.')


def recover(out):
    check(out)
    if os.geteuid() != 0:
        raise RuntimeError('Terminal sudo required for recovery restore')
    with acquire(ROOT):
        state = read(out / 'state.json')
        folder = out / ('recovery-' + str(time.time_ns())); folder.mkdir()
        if state.get('inflight'):
            event = state.pop('inflight'); save(folder / 'interrupted-attempt.json', event)
            if event['phase'] == 'generation':
                trial = state['trajectories'][event['key']]
                row = flow.interrupted_record(event)
                save(Path(event['directory']) / 'interruption.json', row)
                trial['records'].append(row)
                trial.update(terminal='interrupted_attempt_retained', status='environment_error')
            else:
                state['calibration'][event['key']] = {'status': 'environment_error', 'assertion_pass': False,
                                                      'reason': 'interrupted calibration retained'}
            save(out / 'state.json', state)
        try:
            clean(folder / 'restore.log')
            state['restore'] = {'status': 'pass', 'session': str(folder), 'scope': 'project labs stopped'}
        except Exception as exc:
            state['restore'] = {'status': 'environment_error', 'session': str(folder), 'error': str(exc)}
            raise
        finally:
            save(out / 'state.json', state); summarize(out, state)
        print('Interrupted evidence retained; restore', state['restore']['status'])


def status(out):
    # Lock must be sampled before state: a concurrent runner may be starting.
    try:
        lock = acquire(ROOT)
    except RuntimeError:
        active = True
    else:
        active = False; lock.close()
    state = read(out / 'state.json')
    value = summarize(out, state, persist=False)
    value['active_project_lock'] = active
    value['safe_to_power_off'] = not active and not state.get('inflight') and state['restore']['status'] == 'pass'
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'calibrate', 'run', 'resume', 'stop', 'status', 'recover', 'reuse-calibration'])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--max-calls', type=int, default=10**6)
    parser.add_argument('--prep', type=Path, default=prep.OUT, help='offline v2 preparation directory (prepare only)')
    parser.add_argument('--groups', help='comma-separated task groups to generate (prepare only); default all four')
    parser.add_argument('--arm', choices=sorted(prep.ARMS), help='ablation arm: control=frr-system-v1, treatment=frr-system-v4 for OSPF/path (prepare only)')
    args = parser.parse_args(); out = args.out.resolve()
    if args.max_calls < 1:
        parser.error('--max-calls must be >= 1; the manifest max_calls is the hard ceiling')
    if args.action == 'prepare':
        if not args.arm: parser.error('prepare requires --arm')
        prepare(out, args.prep.resolve(), args.arm, set(args.groups.split(',')) if args.groups else None)
    elif args.action == 'check': check(out); print('Fresh-choice v2 source/input hashes verified; zero generation')
    elif args.action == 'stop': (out / 'STOP').touch(); print('Stop requested; abort generation stream and restore; inspect status.')
    elif args.action == 'status': status(out)
    elif args.action == 'recover': recover(out)
    elif args.action == 'reuse-calibration': reuse_calibration(out)
    else: execute(out, args.action, args.max_calls)


if __name__ == '__main__':
    main()
