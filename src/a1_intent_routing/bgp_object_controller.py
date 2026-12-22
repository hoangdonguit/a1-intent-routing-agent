"""Opt-in BGP controller policy, independent of case IDs and experiment paths."""
from copy import deepcopy
import json
from .bgp_plan import digest, semantic_digest
from .bgp_plan_feedback import feedback
from .bgp_object_update import schema

VERSION = 'bgp-object-controller-v1'
REPAIR_INSTRUCTION = (
    'Return bgp-object-update-v1 JSON. For a valid parent, replacement=null '
    'allows complete device objects by stable ID and optionally the entire '
    'policy array; null policies preserves it. Omitted devices are preserved. '
    'Alternatively return a complete replacement with empty device_updates and '
    'null policies. An invalid parent requires replacement. You choose every '
    'network decision. Preserve all original intent constraints. Do not repeat '
    'failed decisions. A nonconnected network statement is not inherently '
    'invalid FRR; calibrated verifier coverage may be narrower.'
)


def repair_payload(initial_payload, history, method, devices):
    if method not in ('A1', 'A2') or not history:
        raise ValueError('Only agents with an observed attempt receive repairs')
    payload = deepcopy(initial_payload)
    # Fixed for both agents, every error category and every repair index.
    payload['format'] = schema(devices)
    payload['messages'].append({'role': 'system', 'content': REPAIR_INSTRUCTION})
    for turn in history[-2:]:
        payload['messages'].append({'role': 'assistant', 'content': turn['content']})
        payload['messages'].append({'role': 'user', 'content':
            'FAIL' if method == 'A1' else feedback('A2', turn['evaluation'], turn.get('plan'))})
    # Explicit current materialized state, not inferred from private failures.
    payload['messages'].append({'role': 'system', 'content': json.dumps(
        {'current_plan': history[-1].get('plan')}, ensure_ascii=False, sort_keys=True)})
    return payload


def terminal(method, index, evaluation, candidate_hash, seen, max_repairs=5):
    if method not in ('B1', 'A1', 'A2') or not 0 <= index <= max_repairs:
        raise ValueError('Invalid trajectory index or method')
    status = evaluation['status']
    if status not in ('pass', 'fail', 'environment_error'):
        raise ValueError('Unsupported grader status')
    if status == 'pass':
        return 'verified_pass'
    if status == 'environment_error':
        # Never ask the model to repair outages, parser limitations or coverage.
        return 'tool_environment'
    if candidate_hash in seen:
        return 'stagnated'
    if method == 'B1' or index == max_repairs:
        return 'budget_exhausted'
    return None


def candidate_identity(plan, raw_content):
    return semantic_digest(plan) if plan is not None else digest(raw_content)
