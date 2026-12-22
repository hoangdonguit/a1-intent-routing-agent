"""Opt-in fresh choice -> atomic-v2 -> evidence-preserving admission.

Payload construction is separate from lab execution. A1 sees literal FAIL only;
A2 uses the existing Control findings. No calibration parent is a generator input.
"""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema.exceptions import ValidationError
from . import bgp_fresh_choice as choice
from . import bgp_patch_acceptance as admission
from . import bgp_object_transaction as atomic
from . import bgp_parent_target_witnesses as bridge
from .bgp_plan import PlanError, unique_json
from .fresh_bgp_flow import target_keys
from .unified_bgp_inline_v6 import feedback_groups

VERSION = 'fresh-choice-atomic-prepost-v1'
ATOMIC_PROMPT = (
    'Return JSON matching the atomic action schema. Every value is your choice. '
    'set_originate replaces the entire list; duplicate or overlapping writes '
    'are rejected as one transaction. The renderer never repairs decisions. '
    'Preserve all public intent requirements. The runner identifies the current '
    'accepted parent below. Your latest proposal may have been rejected; apply '
    'the next transaction to that parent only. Reply only with actions.')


def parse_initial(response, host_prefixes, base):
    if response.get('done') is not True or response.get('done_reason') != 'stop':
        raise PlanError('Incomplete full-choice output; network checks not run')
    try:
        wire = unique_json(response['message']['content'])
        ir, _ = choice.materialize(wire, host_prefixes, base)
    except (ValueError, KeyError, TypeError, ValidationError) as exc:
        if isinstance(exc, PlanError):
            raise
        raise PlanError(str(exc), '$.' + '.'.join(map(str, getattr(exc, 'path', [])))) from exc
    return ir


def payload(initial, method, last_text, last_result, parent=None, frame=None,
            parent_id=None, rejected=None):
    if method not in ('A1', 'A2'):
        raise ValueError('B1 is one-pass and receives no feedback')
    request = deepcopy(initial)
    binding = None
    if parent is None:
        assistant = last_text
    else:
        if frame is None or parent_id is None:
            raise ValueError('Parent requires its scoped evidence and runner ID')
        binding = admission.bind(parent, parent_id)
        request['format'] = atomic.schema({d['id'] for d in parent['devices']})
        request['messages'][0]['content'] = ATOMIC_PROMPT
        assistant = json.dumps({'runner_binding': binding, 'accepted_parent': parent,
                                'latest_own_output': last_text}, ensure_ascii=False,
                               separators=(',', ':'))
    if method == 'A1':
        feedback = 'FAIL'
    else:
        findings = feedback_groups(last_result, parent)
        body = {'status': last_result['status'], 'findings': findings[:8]}
        if rejected:
            body['last_rejected_attempt'] = rejected
        feedback = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    request['messages'] += [{'role': 'assistant', 'content': assistant},
                            {'role': 'user', 'content': feedback}]
    return request, binding


def admit(before, after):
    """Keep original snapshots/verdicts; bridge only actual mapped OUT witnesses."""
    if not admission.verify_snapshot(before) or not admission.verify_snapshot(after):
        raise ValueError('Evidence drift before admission')
    aligned = bridge.align(before, after)
    decision = admission.decide(before, aligned, target_keys(before))
    return aligned, decision


def checkpoint(ir_path, frame_path, ir, frame):
    return {'ir': str(ir_path), 'frame': str(frame_path),
            'ir_sha256': admission.ir_hash(ir), 'frame_sha256': admission.sha(frame_path)}


def load_checkpoint(value):
    ir = json.loads(Path(value['ir']).read_text())
    frame = json.loads(Path(value['frame']).read_text())
    if (admission.ir_hash(ir) != value['ir_sha256'] or
            admission.sha(value['frame']) != value['frame_sha256'] or
            frame['ir_sha256'] != value['ir_sha256'] or
            not admission.verify_snapshot(frame)):
        raise ValueError('Accepted parent/checkpoint drift')
    return ir, frame


def interrupted_record(inflight):
    """An issued call is consumed even when the machine lost power mid-call."""
    return {'round': inflight['round'], 'directory': inflight['directory'],
            'status': 'environment_error', 'reason': 'interrupted_attempt_retained',
            'promote': False, 'metrics': None, 'metrics_unavailable': 'call interrupted',
            'parent_before_sha256': inflight.get('parent_sha256'),
            'parent_after_sha256': inflight.get('parent_sha256')}
