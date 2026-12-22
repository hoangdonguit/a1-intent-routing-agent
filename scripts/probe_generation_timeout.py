"""Three predeclared dev timeout requests, fresh diagnostic only; never resume/relabel.

Same exact payload, model and options; only HTTP deadline changes to900seconds.
No lab mutation and no official evaluation. Passing syntax/BF is not full pass.
"""
from pathlib import Path
import argparse
from collections import Counter
import json

from dev_remediation_pilot import ROOT, generation, read, save, sha, pilot
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.evaluator_health import require_batfish

PARENT = ROOT/'runs/dev-v4-controlled-20261116'
GROUPS = [('dev_ebgp_prefix_01', 'A1'), ('dev_ebgp_prefix_01', 'A2'), ('dev_ebgp_prefix_02', 'A2')]


def parent_observation(parent, branch):
    directory = parent/branch['label']
    if not directory.exists():
        return None
    request = directory/'request.json'
    assert request.is_file() and sha(request) == branch['parent_request_sha256'], 'Parent diagnostic request drift'
    record_path = directory/'record.json'
    if record_path.exists():
        record = read(record_path)
        assert record['request_sha256'] == sha(request)
        for name, digest in record.get('candidate_sha256', {}).items():
            assert sha(directory/'candidate'/name) == digest
        return {'case_id': branch['case_id'], 'method': branch['method'],
                'status': record['evaluation']['status'], 'gate': record['evaluation'].get('gate'),
                'http_seconds': record['http_seconds'], 'metrics': record['metrics'],
                'tool_statuses': {r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},
                'record': str(record_path.resolve()), 'reused_completed_parent': True,
                'source_record_sha256': sha(record_path)}
    raw = directory/'raw-response.json'
    if raw.exists() and raw.stat().st_size:
        raise RuntimeError('Parent has ungraded response; preserve and audit it before reissuing: '+str(raw))
    # In-flight generation before power loss is retained as an unobserved attempt,
    # never reclassified into a new complete response or counted with zero tokens.
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--parent', type=Path, help='Linked power-loss continuation; reuse complete records, retain interrupted attempts')
    args = parser.parse_args()
    with acquire(ROOT):
        rows = read(PARENT/'results.json')
        manifest = read(PARENT/'manifest.json')
        branches = []
        for cid, method in GROUPS:
            trial = next(r for r in rows if (r['case_id'],r['method'],r['repeat']) == (cid,method,0))
            record_path = Path(trial['rounds'][-1])
            record = read(record_path)
            assert record['evaluation']['status'] == 'environment_error'
            assert record['evaluation'].get('error') == 'timed out'
            request_path = record_path.parent/'request.json'
            assert sha(request_path) == record['request_sha256']
            payload = read(request_path)
            public = json.loads(payload['messages'][1]['content'])
            branches.append({'case_id': cid, 'method': method, 'parent_record': str(record_path),
                'parent_request_sha256': sha(request_path), 'parent_repair_index': record['repair_index'],
                'label': cid+'-'+method, 'routers': sorted(public['base_configs']), 'payload': payload})
        args.out.mkdir(parents=True, exist_ok=False)
        sources = [*sorted((ROOT/'src').rglob('*.py')), Path(__file__).resolve(), ROOT/'scripts/dev_remediation_pilot.py']
        plan = {'scope': '3 exact timeout requests from repeat0; fresh diagnostic, no model retry inside original trial, no lab',
                'deadline_seconds': 900, 'previous_deadline_seconds': 300,
                'parent_manifest_sha256': sha(PARENT/'manifest.json'),
                'branches': branches, 'code_sha256': {str(p): sha(p) for p in sources}}
        if args.parent:
            parent_plan = read(args.parent/'plan.json')
            assert [(b['label'],b['parent_request_sha256']) for b in parent_plan['branches']] == [(b['label'],b['parent_request_sha256']) for b in branches]
            plan.update(parent=str(args.parent.resolve()), parent_plan_sha256=sha(args.parent/'plan.json'),
                        continuation_reason='power loss; preserve unobserved old attempt; fresh request in linked diagnostic, not original trial replacement')
        save(args.out/'plan.json', plan)
        client = OllamaClient(manifest['settings']['endpoint'])
        pre = args.out/'model-preflight'
        pre.mkdir()
        guard = ContextGuard(ROOT)
        observations = []
        failure = None
        try:
            pilot.check_model(client, pre)
            require_batfish(ROOT, args.out/'batfish-readiness')
            for branch in branches:
                if args.parent:
                    reused = parent_observation(args.parent, branch)
                    if reused:
                        observations.append(reused)
                        save(args.out/'progress.json', observations)
                        print('REUSE', branch['label'], flush=True)
                        continue
                output = args.out/branch['label']
                try:
                    _, record = generation(branch, branch['payload'], output, client, guard, timeout=900)
                except Exception as exc:
                    observations.append({'case_id': branch['case_id'], 'method': branch['method'],
                         'status': 'environment_error', 'error': f'{type(exc).__name__}: {exc}',
                         'model_call_attempted': (output/'call-started.json').exists(), 'metrics': None})
                    raise
                observations.append({'case_id': branch['case_id'], 'method': branch['method'],
                    'status': record['evaluation']['status'], 'gate': record['evaluation'].get('gate'),
                    'http_seconds': record['http_seconds'], 'metrics': record['metrics'],
                    'tool_statuses': {r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},
                    'record': str((output/'record.json').resolve())})
                save(args.out/'progress.json', observations)
                print(branch['label'], observations[-1], flush=True)
        except Exception as exc:
            failure = f'{type(exc).__name__}: {exc}'
            raise
        finally:
            save(args.out/'summary.json', {'scope': plan['scope'], 'planned': 3, 'attempted': len(observations),
                 'completed_responses': sum('http_seconds' in r for r in observations),
                 'first_error': failure,
                 'counts': dict(Counter(r['status'] for r in observations)), 'records': observations,
                 'interpretation': 'No full pass without lab; original9timeouts unchanged; missing metrics remain null'})


if __name__ == '__main__':
    main()
