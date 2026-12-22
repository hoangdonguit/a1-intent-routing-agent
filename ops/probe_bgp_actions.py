"""One action-contract A2 diagnostic, no retry, no lab mutation or primary writes."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import compare_bgp_7b_objects as pair
from finish_bgp_7b_pair import CorrectedGuard
from a1_intent_routing.bgp_actions import schema, apply, VERSION
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.bgp_plan import unique_json, render, semantic_digest
from a1_intent_routing.bgp_mixed_eligibility import eligibility
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.batfish import verify

OUT = ROOT / 'runs/bgp-actions-a2-20261122-01'
SOURCE = ROOT / 'runs/bgp-mixed-study-20261122-01'
KEY = 'dev_ebgp_prefix_01--A2--0'


def prepare():
    if OUT.exists():
        raise RuntimeError('Preserve existing action diagnostic')
    metadata = pair.metadata(OllamaClient())
    state = json.loads((SOURCE / 'state.json').read_text())
    initial = state['trajectories'][KEY]['rounds'][0]
    if not eligibility(initial['evaluation'])['eligible']:
        raise RuntimeError('No proven mixed native failure eligible')
    old = SOURCE / 'trajectories' / KEY / 'round-1/payload.json'
    previous = json.loads(old.read_text())
    feedback = json.loads(next(m['content'] for m in reversed(previous['messages']) if m['role'] == 'user'))
    public, topology, base, directory = load_case(ROOT, 'dev_ebgp_prefix_01')
    body = {'public': public, 'topology': json.loads((directory / public['topology']).read_text()),
            'base': base, 'current_plan': initial['plan'], 'observed_native_feedback': feedback}
    request = {k: v for k, v in previous.items() if k not in ('messages', 'format')}
    request.update(model=pair.TAG, format=schema(base), messages=[
        {'role': 'system', 'content': (ROOT / 'prompts/bgp-actions-v1.txt').read_text()},
        {'role': 'user', 'content': json.dumps(body, ensure_ascii=False, separators=(',', ':'))}])
    preflight = CorrectedGuard().measure(request)
    if not preflight['within_budget']:
        raise RuntimeError('Action request exceeds unchanged context')
    files = list((ROOT / 'src/a1_intent_routing').glob('*.py'))
    files += [Path(__file__).resolve(), ROOT / 'prompts/bgp-actions-v1.txt',
              ROOT / 'ops/compare_bgp_7b_objects.py', ROOT / 'ops/finish_bgp_7b_pair.py',
              ROOT / 'scripts/count_context_qwen25_ollama.py', ROOT / 'configs/tokenizer-qwen25-7b.json',
              ROOT / 'labs/sixrouter/images.lock.json', SOURCE / 'state.json', old]
    files += [p for p in directory.rglob('*') if p.is_file()]
    OUT.mkdir()
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', preflight)
    dump(OUT / 'metadata.json', metadata)
    dump(OUT / 'plan.json', {'version': VERSION, 'case_id': 'dev_ebgp_prefix_01',
          'scope': 'one saved-parent 7B A2 diagnostic; new output contract, not a frozen benchmark/model comparison',
          'max_calls': 1, 'timeout_seconds': 900, 'primary_updated': False,
          'model_digest': pair.DIGEST, 'parent': initial['plan'],
          'parent_hash': initial['candidate_hash'], 'request_hash': pair.sha(OUT / 'request.json'),
          'files': {str(p.relative_to(ROOT)): pair.sha(p) for p in sorted(set(files))}})
    (OUT / 'plan.sha256').write_text(pair.sha(OUT / 'plan.json') + '\n')
    print('One action-contract call prepared; context', preflight['prompt_tokens'], 'no generation yet.')


def checked():
    if pair.sha(OUT / 'plan.json') != (OUT / 'plan.sha256').read_text().strip():
        raise RuntimeError('Plan drift')
    plan = json.loads((OUT / 'plan.json').read_text())
    if pair.sha(OUT / 'request.json') != plan['request_hash']:
        raise RuntimeError('Request drift')
    for name, expected in plan['files'].items():
        if pair.sha(ROOT / name) != expected:
            raise RuntimeError('Source drift: ' + name)
    return plan


def run():
    plan = checked()
    client = OllamaClient()
    pair.metadata(client)
    request = json.loads((OUT / 'request.json').read_text())
    preflight = CorrectedGuard().measure(request)
    if not preflight['within_budget']:
        raise RuntimeError('Context no longer fits')
    with acquire(ROOT):
        if (OUT / 'call-started.json').exists():
            raise RuntimeError('Already started; retain output, no retry')
        dump(OUT / 'call-started.json', {'time': time.time(), 'max_calls': 1})
        result = {'version': VERSION, 'new_calls': 1, 'primary_updated': False,
                  'full_verified_pass': False, 'lab_status': 'not_run',
                  'status': 'environment_error', 'gate': 'unfinished'}
        try:
            response, elapsed = client.chat_once(request, 900, OUT / 'raw-response.json')
            metrics, missing = metric_snapshot(response)
            result.update(metrics=metrics, missing_metrics=missing, http_seconds=elapsed,
                          done_reason=response.get('done_reason'))
            loaded, _ = client.request('/api/ps')
            dump(OUT / 'loaded-models.json', loaded)
            active = next((m for m in loaded.get('models', []) if m.get('digest') == pair.DIGEST), None)
            if active is None or active.get('context_length') != request['options']['num_ctx']:
                raise RuntimeError('Actual model/context mismatch')
            if response.get('prompt_eval_count') != preflight['prompt_tokens']:
                raise RuntimeError('Tokenizer mismatch')
            try:
                actions = unique_json(response['message']['content'])
                candidate = apply(plan['parent'], actions)
                _, _, base, _ = load_case(ROOT, plan['case_id'])
                configs = render(candidate, base)
            except (ValueError, KeyError, TypeError) as exc:
                result.update(status='fail', gate='raw_action_schema', error=str(exc), raw_schema_valid=False)
                return
            dump(OUT / 'actions.json', actions)
            dump(OUT / 'ir.json', candidate)
            result.update(raw_schema_valid=True, action_count=len(actions['actions']),
                          candidate_hash=semantic_digest(candidate),
                          network_decisions_changed=semantic_digest(candidate) != plan['parent_hash'])
            target = OUT / 'configs'
            target.mkdir()
            for name, text in configs.items():
                (target / (name + '.conf')).write_text(text)
            public, topology, _, directory = load_case(ROOT, plan['case_id'])
            precheck = audit(candidate, public, topology, profile=PROFILE)
            dump(OUT / 'precheck.json', precheck)
            result.update(public_precheck_status=precheck['status'],
                          failed_prechecks=[e['property'] for e in precheck['errors']])
            paths = {n: target / (n + '.conf') for n in configs}
            syntax = syntax_checker(paths, topology,
                        json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(OUT / 'syntax')).to_dict()
            dump(OUT / 'syntax.json', syntax)
            result['syntax_status'] = syntax['status']
            if syntax['status'] != 'pass':
                result.update(status=syntax['status'], gate='rendered_syntax')
                return
            scope = check_protocols(topology, paths, ['bgp'], fixed_asns=public['specification']['bgp']['asns'])
            dump(OUT / 'scope.json', scope)
            result['scope_status'] = scope['status']
            if scope['status'] != 'pass':
                result.update(status=scope['status'], gate='protocol_scope')
                return
            raw = json.loads((directory / 'oracle.json').read_text())
            oracle = CaseOracle.from_dict({k: v for k, v in raw.items() if k != 'prefix_checks'}, topology)
            bf = verify(topology, oracle, paths, OUT / 'batfish', public_spec=public['specification'],
                        prefix_checks=raw.get('prefix_checks', []))
            dump(OUT / 'batfish.json', bf)
            result.update(batfish_status=bf['status'],
                          status='fail' if bf['status'] == 'fail' or precheck['status'] == 'fail' else 'environment_error',
                          gate='offline_diagnostic_lab_not_run')
        except Exception as exc:
            result.update(status='environment_error', gate='probe_environment', error=f'{type(exc).__name__}: {exc}')
            raise
        finally:
            dump(OUT / 'summary.json', result)
            print(json.dumps(result, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'check':
        checked()
        print('Action probe inputs verified, no generation.')
    else:
        run()


if __name__ == '__main__':
    main()
