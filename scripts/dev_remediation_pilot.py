"""Dev-only paired diagnostic: v1/v3, initial + at most one observed-error repair.

Generate without lab mutation using real syntax/Batfish checks. A checked-stage
pass remains environment_error until a separate root replay supplies lab evidence.
This is not an official B1/A1/A2 benchmark or an evaluation resume.
"""
import argparse
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from benchmark_evaluator import ROOT, evaluate, v
from run_benchmark import SETTINGS, pilot
from replay_dev_env_audit import check_other_runners, code_hashes
from a1_intent_routing.agent import save
from a1_intent_routing.benchmark import model_request, select_prompt, load_public
from a1_intent_routing.batfish import verify
from a1_intent_routing.context import ContextGuard, repair_messages
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.evaluation import combine
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.one_pass import parse_configs, ModelOutputError
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import Evidence, syntax_checker
from probe_frr_guidance import inventory

VERSIONS = ('frr-system-v1', 'frr-system-v3-positive-grammar')
TREATMENTS = ('frr-system-v3-positive-grammar', 'frr-system-v4-explicit-policy')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprints():
    paths = [ROOT / '.git/index']
    for folder in ('prompts', 'configs', 'data/benchmark/dev', 'topologies'):
        paths.extend(p for p in (ROOT / folder).rglob('*') if p.is_file())
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def requests(guard, treatment=VERSIONS[1]):
    if treatment not in TREATMENTS:
        raise ValueError('Unknown dev treatment')
    branches = []
    for entry in read(ROOT / 'data/benchmark/manifest.json')['entries']:
        if entry['split'] != 'dev':
            continue
        case = entry['case_id']
        for version in (VERSIONS[0], treatment):
            text, metadata, _ = select_prompt(ROOT, version)
            _, topology, payload = model_request(ROOT, case, 'dev', 'vietnamese', SETTINGS, system_prompt=text)
            context = guard.measure(payload)
            if not context['within_budget']:
                raise RuntimeError('Initial request exceeds context: ' + case)
            branches.append({'label': case + '-' + version, 'case_id': case, 'prompt': metadata,
                             'payload': payload, 'context_preflight': context,
                             'routers': [n.name for n in topology.nodes if n.kind == 'router']})
    if len(branches) != 16:
        raise RuntimeError('Expected exactly 8 dev cases x 2 prompt variants')
    # This comparison changes the system prompt only, not the public representation.
    for old, new in zip(branches[::2], branches[1::2]):
        amended = deepcopy(new['payload'])
        amended['messages'][0] = old['payload']['messages'][0]
        if amended != old['payload']:
            raise RuntimeError('Paired requests differ outside system prompt')
    return branches


def check_references(directory, cases):
    for case in cases:
        evidence = directory / case
        result = read(evidence / 'result.json')
        tools = {r['tool']: r for r in result['reports']}
        if not all(tools.get(t, {}).get('status') == 'pass'
                   for t in ('syntax_checker', 'protocol_scope', 'batfish_verifier')):
            raise RuntimeError('Fresh syntax/Batfish reference not ready: ' + case)
        for path, expected in read(evidence / 'source-hashes.json').items():
            if sha(ROOT / path) != expected:
                raise RuntimeError('Reference evidence source drift: ' + path)


def partial_result(reports):
    # All required tools still include lab: no partial pass may escape this gate.
    if any(r['status'] == 'environment_error' for r in reports):
        return {'status': 'environment_error', 'reports': reports,
                'errors': [dict(e, tool=r['tool']) for r in reports for e in r.get('errors', [])],
                'gate': 'tool_environment'}
    if any(r['status'] == 'fail' for r in reports):
        return {'status': 'fail', 'reports': reports,
                'errors': [dict(e, tool=r['tool']) for r in reports for e in r.get('errors', [])],
                'gate': 'observed_candidate_failure'}
    return dict(combine(reports), gate='lab_not_run')


def check_candidate(case, source, out):
    public, _, topology, _ = load_public(ROOT, case, 'dev')
    configs = {n.name: source / (n.name + '.conf') for n in topology.nodes if n.kind == 'router'}
    syntax = syntax_checker(configs, topology, read(ROOT / 'labs/triangle3/images.lock.json'), Evidence(out / 'syntax')).to_dict()
    reports = [syntax]
    if syntax['status'] == 'pass':
        spec = public['specification']
        scope = check_protocols(topology, configs, spec['allowed_protocols'], fixed_asns=spec.get('bgp', {}).get('asns'))
        reports.append(scope)
        if scope['status'] == 'pass':
            # Evaluator-only read. Oracle/reference contents never enter the public request.
            entry = next(e for e in read(ROOT / 'data/benchmark/manifest.json')['entries'] if e['case_id'] == case and e['split'] == 'dev')
            raw = read(ROOT / entry['path'] / 'oracle.json')
            oracle = CaseOracle.from_dict({k: x for k, x in raw.items() if k != 'prefix_checks'}, topology)
            reports.append(verify(topology, oracle, configs, out / 'batfish', public_spec=spec,
                                  prefix_checks=raw.get('prefix_checks', [])))
    result = partial_result(reports)
    save(out / 'result.json', result)
    return result


def generation(branch, payload, directory, client, guard, timeout=300):
    directory.mkdir(parents=True)
    save(directory / 'request.json', payload)
    started = time.monotonic()
    measured = guard.measure(payload)
    if not measured['within_budget']:
        raise RuntimeError('Repair exceeds full context; no generation called')
    save(directory / 'call-started.json', {'at': datetime.now().astimezone().isoformat(), 'generation_called': True})
    response, latency = client.chat_once(payload, timeout, directory / 'raw-response.json')
    metrics, missing = metric_snapshot(response)
    if response.get('prompt_eval_count') != measured['prompt_tokens']:
        raise RuntimeError('API/local tokenizer input count mismatch')
    loaded, _ = client.request('/api/ps')
    save(directory / 'loaded-models.json', loaded)
    model = next((m for m in loaded.get('models', []) if m.get('name') == payload['model'] or m.get('model') == payload['model']), {})
    if model.get('context_length') != payload['options']['num_ctx']:
        raise RuntimeError('Actual context differs from pinned request')
    tool_start = time.monotonic()
    try:
        configs = parse_configs(response, branch['routers'])
    except ModelOutputError as exc:
        result = {'status': 'fail', 'reports': [], 'errors': [exc.finding(directory / 'raw-response.json')], 'gate': 'output_contract_or_policy'}
    else:
        candidate = directory / 'candidate'
        candidate.mkdir()
        for name, text in configs.items():
            (candidate / (name + '.conf')).write_text(text)
        result = check_candidate(branch['case_id'], candidate, directory / 'verification')
    record = {'case_id': branch['case_id'], 'generation_timeout_seconds': timeout, 'request_sha256': sha(directory / 'request.json'),
              'metrics': metrics, 'unavailable': missing, 'context_preflight': measured,
              'actual_context_length': model['context_length'], 'http_seconds': latency,
              'tool_seconds': time.monotonic() - tool_start, 'total_seconds': time.monotonic() - started,
              'evaluation': result, 'official_benchmark': False, 'lab_applied': False}
    record['candidate_sha256'] = {p.name: sha(p) for p in (directory / 'candidate').glob('*.conf')}
    save(directory / 'record.json', record)
    return response, record


def run_generation(plan, out):
    client = OllamaClient(SETTINGS['endpoint'])
    guard = ContextGuard(ROOT)
    pre = out / 'model-preflight'
    pre.mkdir()
    pilot.check_model(client, pre)
    template = read(pre / 'model-preflight.json')['show']['template']
    if hashlib.sha256(template.encode()).hexdigest() != read(ROOT / 'configs/tokenizer.json')['ollama_template_sha256']:
        raise RuntimeError('Model template differs from pinned tokenizer')
    require_batfish(ROOT, out / 'batfish-readiness')
    before = inventory()
    save(out / 'containers-before.json', before)
    rows, error = [], None
    try:
        for branch in plan['branches']:
            require_batfish(ROOT, out / ('health-' + branch['label']))
            directory = out / branch['label']
            directory.mkdir()
            payload = deepcopy(branch['payload'])
            records = []
            for index in range(2):
                response, record = generation(branch, payload, directory / f'round-{index}', client, guard)
                records.append(record)
                print(branch['label'], 'round', index, 'status', record['evaluation']['status'],
                      'gate', record['evaluation']['gate'], flush=True)
                result = record['evaluation']
                if result['status'] != 'fail' or index == 1:
                    break
                messages, selection = repair_messages(branch['payload']['messages'], response, 'A2', result, branch['payload'], guard)
                payload = deepcopy(branch['payload'])
                payload['messages'] = messages
                save(directory / 'repair-selection.json', selection)
            last = records[-1]['evaluation']
            row = {'label': branch['label'], 'case_id': branch['case_id'], 'prompt': branch['prompt']['version'],
                   'status': last['status'], 'gate': last['gate'], 'generation_calls': len(records),
                   'first_stage_status': {r['tool']: r['status'] for r in records[0]['evaluation'].get('reports', [])},
                   'final_stage_status': {r['tool']: r['status'] for r in last.get('reports', [])},
                   'rounds': [str(directory / f'round-{i}' / 'record.json') for i in range(len(records))],
                   'intent_pass': False, 'lab_status': 'not_run'}
            save(directory / 'summary.json', row)
            rows.append(row)
            save(out / 'results.json', rows)
            if last['status'] == 'environment_error' and last['gate'] != 'lab_not_run':
                raise RuntimeError('Tool environment blocked; stop before next generation')
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    finally:
        after = inventory()
        save(out / 'containers-after.json', after)
        integrity = {'existing_containers_unchanged': before == after,
                     'protected_unchanged': fingerprints() == plan['protected_hashes'],
                     'code_unchanged': code_hashes() == plan['code_hashes']}
        complete = error is None and len(rows) == 16 and all(integrity.values())
        save(out / 'summary.json', {'diagnostic_status': 'completed' if complete else 'blocked',
             'official_benchmark': False, 'full_intent_status': 'environment_error',
             'unavailable': ['clean lab replay and convergence/path evidence'],
             'generation_calls': len(list(out.rglob('call-started.json'))), 'records': rows,
             'first_error': error, 'integrity': integrity})
    return 0 if complete else 2


def fault_assertion(result, target):
    """Match the same target in both tools, using canonical flow IDs."""
    matches = {}
    for tool in ('lab_ping_tester', 'batfish_verifier'):
        wanted = target['property']
        if tool == 'lab_ping_tester':
            wanted = wanted.replace('ospf_interface:', 'ospf_interface.')
        matches[tool] = []
        for report in result.get('reports', []):
            if report['tool'] != tool or report.get('status') not in ('pass', 'fail'):
                continue
            for check in report.get('checks', []):
                actual = (check.get('property_id', check.get('property'))
                          if wanted.startswith('traffic:') else check.get('property'))
                if (actual == wanted and check.get('status') == 'fail' and check.get('evidence')
                        and (target['device'] is None or check.get('device') == target['device'])):
                    matches[tool].append(check)
    syntax_pass = any(r['tool'] == 'syntax_checker' and r.get('status') == 'pass'
                      for r in result.get('reports', []))
    return {'assertion_pass': result.get('status') == 'fail' and syntax_pass and all(matches.values()),
            'targeted_failures': matches}


def verify_saved(source, out):
    """No generation: references/fault controls, then every materialized candidate."""
    v.lab.require_root()
    summary = read(source / 'summary.json')
    if summary.get('diagnostic_status') != 'completed':
        raise RuntimeError('Generation diagnostic is incomplete; preserve partial artifacts')
    rows, restore, error = [], [], None
    try:
        # Fresh current reference and fault controls must pass before candidate replay.
        # Reuse the mutator and evaluator directly under this process's lock;
        # nested CLI runners would try to reacquire the same flock and fail.
        from benchmark_faults import mutate
        controls, faults = [], []
        for entry in read(ROOT / 'data/benchmark/manifest.json')['entries']:
            if entry['split'] != 'dev':
                continue
            case = entry['case_id']
            source_case = ROOT / entry['path']
            require_batfish(ROOT, out / ('health-reference-' + case))
            result = evaluate(case, 'dev', source_case / 'reference', out / 'references' / case)
            controls.append({'case_id': case, 'status': result['status']})
            save(out / 'references/summary.json', {'records': controls})
            print('REFERENCE', case, result['status'], flush=True)
            if result['status'] != 'pass':
                raise RuntimeError('Reference readiness failed: ' + case)
            directory = out / 'faults' / case
            directory.mkdir(parents=True)
            target = mutate(source_case, read(source_case / 'public.json'), directory / 'candidate')
            result = evaluate(case, 'dev', directory / 'candidate', directory / 'evaluation')
            assertion = fault_assertion(result, target)
            passed = assertion['assertion_pass']
            faults.append({'case_id': case, 'target': target, 'observed': result['status'], **assertion})
            save(out / 'faults/summary.json', {'entries': faults, 'all_assertions_pass': all(r['assertion_pass'] for r in faults)})
            print('FAULT', case, result['status'], 'target_detected', passed, flush=True)
            if not passed:
                raise RuntimeError('Fault readiness failed: ' + case)
        for branch in summary['records']:
            for record_path in branch['rounds']:
                directory = Path(record_path).parent
                record = read(record_path)
                if record['request_sha256'] != sha(directory / 'request.json'):
                    raise RuntimeError('Saved request hash mismatch')
                if not (directory / 'candidate').exists():
                    continue
                if record['candidate_sha256'] != {p.name: sha(p) for p in (directory / 'candidate').glob('*.conf')}:
                    raise RuntimeError('Saved candidate hash mismatch')
                require_batfish(ROOT, out / ('health-' + branch['label'] + '-' + directory.name))
                target = out / 'candidates' / branch['label'] / directory.name
                result = evaluate(branch['case_id'], 'dev', directory / 'candidate', target)
                rows.append({'label': branch['label'], 'case_id': branch['case_id'], 'round': directory.name,
                             'status': result['status'], 'result': str(target / 'result.json')})
                save(out / 'results.json', rows)
                print(branch['label'], directory.name, 'full replay', result['status'], flush=True)
                if result['status'] == 'environment_error':
                    raise RuntimeError('Candidate replay environment failure; preserve all results')
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    finally:
        for label, script, action in [('six-destroy', 'six_lab.py', 'destroy'), ('triangle-reset', 'lab.py', 'reset')]:
            try:
                ev = Evidence(out / 'restore' / label)
                result = ev.run([sys.executable, str(ROOT / 'scripts' / script), action], timeout=600, check=False)
                restore.append({'step': label, 'exit_code': result.returncode, 'evidence': ev.last})
            except Exception as exc:
                restore.append({'step': label, 'exit_code': None, 'error': str(exc)})
        complete = error is None and all(r['exit_code'] == 0 for r in restore)
        save(out / 'summary.json', {'diagnostic_status': 'completed' if complete else 'blocked',
            'official_benchmark': False, 'scope': 'dev saved-candidate replay; no model generation',
            'records': rows, 'restore': restore, 'first_error': error})
        counts = {status: sum(r['status'] == status for r in rows)
                  for status in ('pass', 'fail', 'environment_error')}
        print('REPLAY', 'completed' if complete else 'blocked', 'candidate_evaluations', len(rows),
              'counts', counts, 'summary', out / 'summary.json', flush=True)
        if error:
            print('BLOCKED', error, flush=True)
    return 0 if complete else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'generate', 'verify'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plan', type=Path)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--reference-evidence', type=Path)
    parser.add_argument('--grammar-evidence', type=Path)
    parser.add_argument('--treatment', choices=TREATMENTS, default=VERSIONS[1])
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        parser.error('Output exists; no overwrite, resume or retry')
    with acquire(ROOT):
        check_other_runners()
        if args.action == 'verify':
            if not args.source:
                parser.error('--source required')
            v.lab.require_root()
            source = args.source.resolve()
            plan = read(source / 'plan.json')
            if plan['protected_hashes'] != fingerprints() or plan['code_hashes'] != code_hashes():
                parser.error('Prepared code/input drift; inspect before creating a new audit plan')
            out.mkdir(parents=True)
            save(out / 'plan.json', plan)
            return verify_saved(source, out)
        if args.action == 'prepare':
            if not args.reference_evidence or not args.grammar_evidence:
                parser.error('--reference-evidence and --grammar-evidence required')
            references = args.reference_evidence.resolve()
            grammar = args.grammar_evidence.resolve()
            if read(grammar)['all_assertions_pass'] is not True:
                parser.error('Real FRR grammar probes not ready')
            branches = requests(ContextGuard(ROOT), args.treatment)
            check_references(references, {r['case_id'] for r in branches})
            plan = {'schema_version': 1, 'official_benchmark': False, 'split': 'dev', 'input_mode': 'vietnamese',
                    'scope': '8 dev x v1/treatment; one initial + at most one A2 observed-error repair; one repeat',
                    'treatment': args.treatment,
                    'maximum_generation_calls': 32, 'settings': SETTINGS, 'branches': branches,
                    'reference_evidence': str(references), 'grammar_evidence': str(grammar),
                    'readiness_scope': 'syntax and Batfish only; no lab certificate',
                    'evidence_sha256': {str(grammar): sha(grammar), **{str(f): sha(f) for f in references.rglob('*.json')}},
                    'protected_hashes': fingerprints(), 'code_hashes': code_hashes(),
                    'prepared_at': datetime.now().astimezone().isoformat()}
            out.mkdir(parents=True)
            save(out / 'plan.json', plan)
            print(out / 'plan.json')
            return 0
        if not args.plan:
            parser.error('--plan required')
        plan = read(args.plan)
        if plan['protected_hashes'] != fingerprints() or plan['code_hashes'] != code_hashes() or plan['settings'] != SETTINGS:
            parser.error('Prepared code/input drift; prepare a new plan')
        if plan['split'] != 'dev' or plan['official_benchmark'] is not False or plan['branches'] != requests(ContextGuard(ROOT), plan.get('treatment', VERSIONS[1])):
            parser.error('Only the exact prepared dev diagnostic is allowed')
        if any(sha(path) != expected for path, expected in plan['evidence_sha256'].items()):
            parser.error('Readiness evidence drift')
        out.mkdir(parents=True)
        save(out / 'plan.json', plan)
        return run_generation(plan, out)


if __name__ == '__main__':
    sys.exit(main())
