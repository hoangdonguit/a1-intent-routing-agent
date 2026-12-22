"""Two fixed 7B repairs against saved 4B requests. No lab reset or retry."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_hybrid_eval import dump, load_case
from a1_intent_routing.bgp_object_update import apply
from a1_intent_routing.bgp_plan import unique_json, render, semantic_digest, digest
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import syntax_checker, Evidence
from run_7b_bgp_survey import SurveyGuard

TAG = 'qwen2.5:7b-instruct-q4_K_M'
DIGEST = '845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e'
OUT = ROOT / 'runs/bgp-object-7b-paired-20261122-01'
OLD = ROOT / 'runs/bgp-mixed-study-20261122-01'
VERSION = 'bgp-object-model-pair-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def paired_payload(source):
    request = deepcopy(source)
    request['model'] = TAG
    restored = deepcopy(request)
    restored['model'] = source['model']
    if restored != source:
        raise RuntimeError('Only the model tag may change')
    return request


def metadata(client):
    version, _ = client.request('/api/version')
    tags, _ = client.request('/api/tags')
    model = next(m for m in tags['models'] if m['name'] == TAG)
    show, _ = client.request('/api/show', {'model': TAG})
    tokenizer = json.loads((ROOT / 'configs/tokenizer-qwen25-7b.json').read_text())
    if version['version'] != '0.40.16' or model['digest'] != DIGEST:
        raise RuntimeError('Pinned engine/model differs')
    if sha_text(show['template']) != tokenizer['ollama_template_sha256']:
        raise RuntimeError('7B template differs from calibrated tokenizer')
    return {'version': version, 'model': model, 'show': show}


def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def prepare():
    if OUT.exists():
        raise RuntimeError('Preserve existing comparison')
    info = metadata(OllamaClient())
    state = json.loads((OLD / 'state.json').read_text())
    branches = []
    paths = [OLD / 'state.json', OLD / 'manifest.json', Path(__file__).resolve(),
             ROOT / 'ops/run_7b_bgp_survey.py', ROOT / 'scripts/count_context_qwen25.py',
             ROOT / 'configs/tokenizer-qwen25-7b.json',
             ROOT / 'labs/sixrouter/images.lock.json']
    paths += list((ROOT / 'src/a1_intent_routing').glob('*.py'))
    for method in ('A1', 'A2'):
        key = 'dev_ebgp_prefix_01--' + method + '--0'
        trajectory = state['trajectories'][key]
        if trajectory['terminal'] != 'stagnated' or len(trajectory['rounds']) != 2:
            raise RuntimeError('Need the audited 4B stagnation control')
        directory = OLD / 'trajectories' / key / 'round-1'
        source = json.loads((directory / 'payload.json').read_text())
        request = paired_payload(source)
        context = SurveyGuard().measure(request)
        if not context['within_budget']:
            raise RuntimeError('Unchanged context does not fit 7B: ' + method)
        branches.append({'method': method, 'request': request, 'preflight': context,
                         'parent': trajectory['rounds'][0]['plan'],
                         'four_b_control': str(directory.relative_to(ROOT)),
                         'four_b_metrics': trajectory['rounds'][1]['metrics'],
                         'parent_semantic_hash': trajectory['rounds'][0]['candidate_hash']})
        paths += [directory / 'payload.json', directory / 'record.json', directory / 'raw-response.json']
    _, _, _, case = load_case(ROOT, 'dev_ebgp_prefix_01')
    paths += [p for p in case.rglob('*') if p.is_file()]
    OUT.mkdir()
    dump(OUT / 'metadata.json', info)
    dump(OUT / 'plan.json', {'version': VERSION, 'case_id': 'dev_ebgp_prefix_01',
          'scope': 'one dev saved-initial diagnostic; 4B/7B model-family comparison, not parameter-count causal effect',
          'maximum_new_calls': 2, 'timeout_seconds_per_call': 900,
          'no_retry': True, 'primary_updated': False, 'model_digest': DIGEST,
          'branches': branches, 'files': {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths))}})
    (OUT / 'plan.sha256').write_text(sha(OUT / 'plan.json') + '\n')
    print('Prepared exactly two 7B repair calls; payload changes only model tag.')


def checked():
    if sha(OUT / 'plan.json') != (OUT / 'plan.sha256').read_text().strip():
        raise RuntimeError('Plan drift')
    plan = json.loads((OUT / 'plan.json').read_text())
    for name, expected in plan['files'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError('Frozen source drift: ' + name)
    return plan


def run():
    plan = checked()
    client = OllamaClient()
    metadata(client)
    with acquire(ROOT):
        if (OUT / 'started.json').exists():
            raise RuntimeError('Already started; audit partial output, never retry automatically')
        dump(OUT / 'started.json', {'time': time.time(), 'maximum_calls': 2})
        summary = {'version': VERSION, 'records': [], 'new_calls_started': 0,
                   'primary_updated': False, 'lab_applied': False, 'full_verified_pass': False}
        try:
            public, topology, base, _ = load_case(ROOT, plan['case_id'])
            for branch in plan['branches']:
                if (OUT / 'STOP').exists():
                    summary['stop_reason'] = 'stop_requested'
                    break
                directory = OUT / branch['method']
                directory.mkdir()
                request = branch['request']
                measured = SurveyGuard().measure(request)
                if not measured['within_budget']:
                    raise RuntimeError('Context preflight failed')
                dump(directory / 'payload.json', request)
                dump(directory / 'preflight.json', measured)
                dump(directory / 'call-started.json', {'time': time.time()})
                summary['new_calls_started'] += 1
                dump(OUT / 'summary.json', summary)
                print('START 7B', branch['method'], 'tokens', measured['prompt_tokens'], flush=True)
                response, elapsed = client.chat_once(request, 900, directory / 'raw-response.json')
                loaded, _ = client.request('/api/ps')
                dump(directory / 'loaded-models.json', loaded)
                metrics, missing = metric_snapshot(response)
                active = next((m for m in loaded.get('models', []) if m.get('digest') == DIGEST), None)
                row = {'method': branch['method'], 'metrics': metrics, 'metrics_unavailable': missing,
                       'http_seconds': elapsed, 'raw_update_valid': False,
                       'full_verified_pass': False, 'lab_status': 'not_run',
                       'messages_hash': digest(request['messages']), 'options_hash': digest(request['options'])}
                summary['records'].append(row)
                if active is None or active.get('context_length') != request['options']['num_ctx']:
                    raise RuntimeError('Loaded model/context mismatch')
                if response.get('prompt_eval_count') != measured['prompt_tokens']:
                    row.update(gate='tokenizer_mismatch', api_prompt_tokens=response.get('prompt_eval_count'),
                               preflight_prompt_tokens=measured['prompt_tokens'])
                    raise RuntimeError('Actual prompt token count differs; do not accept candidate')
                try:
                    update = unique_json(response.get('message', {}).get('content', ''))
                    candidate = apply(branch['parent'], update, base)
                    configs = render(candidate, base)
                except (ValueError, TypeError, KeyError) as exc:
                    row.update(gate='raw_update_schema', error=str(exc), status='fail')
                else:
                    dump(directory / 'update.json', update)
                    dump(directory / 'ir.json', candidate)
                    target = directory / 'configs'
                    target.mkdir()
                    for name, text in configs.items():
                        (target / (name + '.conf')).write_text(text)
                    precheck = audit(candidate, public, topology, profile=PROFILE)
                    dump(directory / 'precheck.json', precheck)
                    syntax = syntax_checker({n: target / (n + '.conf') for n in base}, topology,
                               json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()),
                               Evidence(directory / 'syntax')).to_dict()
                    dump(directory / 'syntax.json', syntax)
                    row.update(raw_update_valid=True, candidate_hash=semantic_digest(candidate),
                               network_decisions_changed=semantic_digest(candidate) != branch['parent_semantic_hash'],
                               exact_parent_equal=candidate == branch['parent'],
                               rendered_syntax_status=syntax['status'], public_precheck_status=precheck['status'],
                               status='fail' if syntax['status'] == 'fail' or precheck['status'] == 'fail' else 'environment_error',
                               gate='offline_only_lab_not_run',
                               precheck_failed_properties=[e['property'] for e in precheck['errors']])
                dump(directory / 'record.json', row)
                dump(OUT / 'summary.json', summary)
                print('END 7B', branch['method'], json.dumps(row, ensure_ascii=False), flush=True)
        except Exception as exc:
            summary['error'] = f'{type(exc).__name__}: {exc}'
            raise
        finally:
            dump(OUT / 'summary.json', summary)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'status', 'stop'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'check':
        checked()
        print('Paired sources/options/feedback/contract hashes verified.')
    elif args.action == 'run':
        run()
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
        print('Will stop before the next call; wait for current bounded call to finish.')
    else:
        print((OUT / 'summary.json').read_text() if (OUT / 'summary.json').exists() else 'No calls yet')


if __name__ == '__main__':
    main()
