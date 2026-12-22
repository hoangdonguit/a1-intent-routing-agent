"""Counter calibration revision: audit saved A1, generate A2 exactly once."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import compare_bgp_7b_objects as pair
from a1_intent_routing.bgp_hybrid_eval import dump, load_case
from a1_intent_routing.bgp_plan import unique_json, render, semantic_digest, digest
from a1_intent_routing.bgp_object_update import apply
from a1_intent_routing.bgp_public_precheck import audit, PROFILE
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.ollama_client import metric_snapshot

OLD = pair.OUT
NEW = ROOT / 'runs/bgp-object-7b-paired-20261122-02'


class CorrectedGuard:
    def measure(self, payload):
        result = subprocess.run([str(ROOT / 'runs/tokenizer-venv/bin/python'),
                     str(ROOT / 'scripts/count_context_qwen25_ollama.py')],
                     input=json.dumps({'messages': payload['messages']}, ensure_ascii=False),
                     text=True, capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError(result.stderr)
        measured = json.loads(result.stdout)
        limit = payload['options']['num_ctx']
        reserved = payload['options']['num_predict']
        return dict(measured, context_limit=limit, reserved_output=reserved, margin=64,
                    within_budget=measured['prompt_tokens'] + reserved + 64 <= limit)


def audit_a1():
    old_plan = json.loads((OLD / 'plan.json').read_text())
    branch = next(b for b in old_plan['branches'] if b['method'] == 'A1')
    directory = OLD / 'A1'
    request = json.loads((directory / 'payload.json').read_text())
    response = json.loads((directory / 'raw-response.json').read_text())
    measured = CorrectedGuard().measure(request)
    if measured['prompt_tokens'] != response['prompt_eval_count'] or not measured['within_budget']:
        raise RuntimeError('Corrected source-derived counter still differs from API')
    public, topology, base, _ = load_case(ROOT, old_plan['case_id'])
    metrics, missing = metric_snapshot(response)
    row = {'method': 'A1', 'reused_generation': True,
           'reused_from': str(directory.relative_to(ROOT)),
           'original_gate': 'tokenizer_mismatch', 'counter_calibration': measured,
           'metrics': metrics, 'metrics_unavailable': missing, 'raw_update_valid': False,
           'full_verified_pass': False, 'lab_status': 'not_run',
           'messages_hash': digest(request['messages']), 'options_hash': digest(request['options'])}
    target = NEW / 'A1'
    target.mkdir()
    try:
        update = unique_json(response['message']['content'])
        candidate = apply(branch['parent'], update, base)
        configs = render(candidate, base)
    except (ValueError, KeyError, TypeError) as exc:
        row.update(status='fail', gate='raw_update_schema', error=str(exc))
    else:
        dump(target / 'update.json', update)
        dump(target / 'ir.json', candidate)
        destination = target / 'configs'
        destination.mkdir()
        for name, text in configs.items():
            (destination / (name + '.conf')).write_text(text)
        precheck = audit(candidate, public, topology, profile=PROFILE)
        dump(target / 'precheck.json', precheck)
        syntax = syntax_checker({n: destination / (n + '.conf') for n in base}, topology,
                    json.loads((ROOT / 'labs/sixrouter/images.lock.json').read_text()),
                    Evidence(target / 'syntax')).to_dict()
        dump(target / 'syntax.json', syntax)
        row.update(raw_update_valid=True, candidate_hash=semantic_digest(candidate),
                   network_decisions_changed=semantic_digest(candidate) != branch['parent_semantic_hash'],
                   exact_parent_equal=candidate == branch['parent'],
                   rendered_syntax_status=syntax['status'], public_precheck_status=precheck['status'],
                   status='fail' if syntax['status'] == 'fail' or precheck['status'] == 'fail' else 'environment_error',
                   gate='offline_only_lab_not_run',
                   precheck_failed_properties=[e['property'] for e in precheck['errors']])
    dump(target / 'record.json', row)
    return row


def prepare():
    pair.checked()
    original = json.loads((OLD / 'summary.json').read_text())
    if original['new_calls_started'] != 1 or original['records'][0]['gate'] != 'tokenizer_mismatch':
        raise RuntimeError('Expected one retained calibration-mismatch call, no other generations')
    pair.OUT = NEW
    pair.SurveyGuard = CorrectedGuard
    pair.prepare()
    row = audit_a1()
    plan = json.loads((NEW / 'plan.json').read_text())
    plan.update(version='bgp-object-model-pair-counter-v2', maximum_new_calls=1,
                maximum_total_candidate_calls_including_retained_a1=2,
                revision_reason='Pinned Ollama template gathers all system messages; HF template preserves separate system roles. Correct counting, unchanged requests; retain A1, never regenerate it.',
                source_reference='https://github.com/ollama/ollama/blob/v0.40.16/template/template.go#L339-L354',
                retained_a1_record=row)
    plan['branches'] = [b for b in plan['branches'] if b['method'] == 'A2']
    sources = [Path(__file__).resolve(), ROOT / 'scripts/count_context_qwen25_ollama.py',
               ROOT / 'src/a1_intent_routing/qwen25_ollama_template.py', OLD / 'plan.json',
               OLD / 'summary.json', OLD / 'A1/raw-response.json', OLD / 'A1/payload.json']
    sources += [p for p in (NEW / 'A1').rglob('*') if p.is_file()]
    plan['files'].update({str(p.relative_to(ROOT)): pair.sha(p) for p in sources})
    dump(NEW / 'plan.json', plan)
    (NEW / 'plan.sha256').write_text(pair.sha(NEW / 'plan.json') + '\n')
    print('Retained A1 audited; only A2 remains. No repeat of A1 generation.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        pair.OUT = NEW
        pair.SurveyGuard = CorrectedGuard
        plan = pair.checked()
        if args.action == 'check':
            print('Counter revision and retained A1 provenance verified.')
        else:
            try:
                pair.run()
            finally:
                path = NEW / 'summary.json'
                if path.exists():
                    summary = json.loads(path.read_text())
                    summary['version'] = plan['version']
                    summary['records'].insert(0, plan['retained_a1_record'])
                    summary['retained_prior_calls'] = 1
                    summary['maximum_total_candidate_calls'] = 2
                    dump(path, summary)


if __name__ == '__main__':
    main()
