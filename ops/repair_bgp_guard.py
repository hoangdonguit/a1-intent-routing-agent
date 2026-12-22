"""One public-guard feedback repair; original accepted parent stays immutable."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_actions as old
from a1_intent_routing.bgp_action_guard import stage, feedback, RejectedTransaction, VERSION
from a1_intent_routing.bgp_actions import schema
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from a1_intent_routing.bgp_plan import unique_json, render, semantic_digest
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.batfish import verify
from finish_bgp_7b_pair import CorrectedGuard

OUT = ROOT / 'runs/bgp-action-guard-repair-20261122-01'


def prepare():
    previous = old.checked()
    public, topology, base, directory = load_case(ROOT, previous['case_id'])
    rejected = json.loads((old.OUT / 'actions.json').read_text())
    try:
        stage(previous['parent'], rejected, public, topology)
    except RejectedTransaction as exc:
        report = exc.report
    else:
        raise RuntimeError('Expected rejected transaction, no arbitrary new repair')
    request = json.loads((old.OUT / 'request.json').read_text())
    body = json.loads(request['messages'][1]['content'])
    body.update(rejected_transaction=rejected,
                public_guard_feedback=json.loads(feedback('A2', report)))
    request['messages'][0]['content'] += ('\nThe previous action transaction was rejected in full. '
        'Return a replacement action list applied to current_plan, NOT a patch on the rejected staged result. '
        'Fix the public guard violations and the observed native failures. Do not reproduce unnecessary rejected changes.')
    request['messages'][1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    request['format'] = schema(base)
    measured = CorrectedGuard().measure(request)
    if not measured['within_budget']:
        raise RuntimeError('Unchanged context does not fit')
    old.pair.metadata(OllamaClient())
    sources = list((ROOT / 'src/a1_intent_routing').glob('*.py'))
    sources += [Path(__file__).resolve(), ROOT / 'ops/probe_bgp_actions.py',
                ROOT / 'ops/finish_bgp_7b_pair.py', ROOT / 'ops/compare_bgp_7b_objects.py',
                ROOT / 'scripts/count_context_qwen25_ollama.py', ROOT / 'configs/tokenizer-qwen25-7b.json',
                ROOT / 'labs/sixrouter/images.lock.json']
    sources += [p for p in old.OUT.rglob('*') if p.is_file() and p.name != 'terminal.log']
    sources += [p for p in directory.rglob('*') if p.is_file()]
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', measured)
    dump(OUT / 'previous-guard.json', report)
    dump(OUT / 'plan.json', {'version': VERSION, 'case_id': previous['case_id'],
          'parent': previous['parent'], 'parent_hash': previous['parent_hash'],
          'max_calls': 1, 'timeout_seconds': 900, 'primary_updated': False,
          'scope': 'one guarded A2 follow-up, not a frozen method comparison',
          'request_hash': old.pair.sha(OUT / 'request.json'),
          'files': {str(p.relative_to(ROOT)): old.pair.sha(p) for p in sorted(set(sources))}})
    (OUT / 'plan.sha256').write_text(old.pair.sha(OUT / 'plan.json') + '\n')
    print('One guard-feedback call prepared; input', measured['prompt_tokens'], 'no generation yet.')


def checked():
    if old.pair.sha(OUT / 'plan.json') != (OUT / 'plan.sha256').read_text().strip():
        raise RuntimeError('Plan drift')
    plan = json.loads((OUT / 'plan.json').read_text())
    if old.pair.sha(OUT / 'request.json') != plan['request_hash']:
        raise RuntimeError('Request drift')
    for name, expected in plan['files'].items():
        if old.pair.sha(ROOT / name) != expected:
            raise RuntimeError('Source drift: ' + name)
    return plan


def run():
    plan = checked()
    client = OllamaClient()
    old.pair.metadata(client)
    request = json.loads((OUT / 'request.json').read_text())
    measured = CorrectedGuard().measure(request)
    if not measured['within_budget']:
        raise RuntimeError('Context preflight failed')
    with acquire(ROOT):
        if (OUT / 'call-started.json').exists():
            raise RuntimeError('No retry; preserve prior attempt')
        dump(OUT / 'call-started.json', {'time': time.time(), 'max_calls': 1})
        result = {'version': VERSION, 'new_calls': 1, 'primary_updated': False,
                  'full_verified_pass': False, 'lab_status': 'not_run', 'status': 'environment_error'}
        try:
            response, elapsed = client.chat_once(request, 900, OUT / 'raw-response.json')
            metrics, missing = metric_snapshot(response)
            result.update(metrics=metrics, missing_metrics=missing, http_seconds=elapsed,
                          done_reason=response.get('done_reason'))
            loaded, _ = client.request('/api/ps')
            dump(OUT / 'loaded-models.json', loaded)
            active = next((m for m in loaded.get('models', []) if m.get('digest') == old.pair.DIGEST), None)
            if active is None or active.get('context_length') != request['options']['num_ctx']:
                raise RuntimeError('Actual model/context mismatch')
            if response.get('prompt_eval_count') != measured['prompt_tokens']:
                raise RuntimeError('Tokenizer mismatch')
            try:
                actions = unique_json(response['message']['content'])
                dump(OUT / 'actions.json', actions)
                public, topology, base, directory = load_case(ROOT, plan['case_id'])
                candidate, guard = stage(plan['parent'], actions, public, topology)
            except RejectedTransaction as exc:
                dump(OUT / 'guard.json', exc.report)
                result.update(raw_schema_valid=True, public_guard_status='fail', status='fail',
                              gate='transaction_rejected', errors=exc.report['errors'])
                return
            except (ValueError, KeyError, TypeError) as exc:
                result.update(raw_schema_valid=False, status='fail', gate='raw_action_schema', error=str(exc))
                return
            dump(OUT / 'guard.json', guard)
            dump(OUT / 'ir.json', candidate)
            result.update(raw_schema_valid=True, public_guard_status='pass',
                          action_count=len(actions['actions']), candidate_hash=semantic_digest(candidate),
                          network_decisions_changed=semantic_digest(candidate) != plan['parent_hash'])
            target = OUT / 'configs'
            target.mkdir()
            for name, text in render(candidate, base).items():
                (target / (name + '.conf')).write_text(text)
            paths = {name: target / (name + '.conf') for name in base}
            syntax = syntax_checker(paths, topology,
                     json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()), Evidence(OUT / 'syntax')).to_dict()
            dump(OUT / 'syntax.json', syntax)
            result['syntax_status'] = syntax['status']
            if syntax['status'] != 'pass':
                result.update(status=syntax['status'], gate='syntax')
                return
            scope = check_protocols(topology, paths, ['bgp'], fixed_asns=public['specification']['bgp']['asns'])
            dump(OUT / 'scope.json', scope)
            result['scope_status'] = scope['status']
            if scope['status'] != 'pass':
                result.update(status=scope['status'], gate='scope')
                return
            raw = json.loads((directory / 'oracle.json').read_text())
            oracle = CaseOracle.from_dict({k: v for k, v in raw.items() if k != 'prefix_checks'}, topology)
            bf = verify(topology, oracle, paths, OUT / 'batfish', public_spec=public['specification'],
                        prefix_checks=raw.get('prefix_checks', []))
            dump(OUT / 'batfish.json', bf)
            result.update(batfish_status=bf['status'],
                          status='fail' if bf['status'] == 'fail' else 'environment_error',
                          gate='offline_complete_lab_not_run')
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
        print('Guard feedback/source hashes verified; no generation.')
    else:
        run()


if __name__ == '__main__':
    main()
