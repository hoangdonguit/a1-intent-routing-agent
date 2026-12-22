"""Fresh-choice v2 helpers: repeated-request guard and undefined-binding feedback.

Pure functions, no model or lab access. The closed fresh-choice-v1 campaign
locks the older modules, so these are additive; the wire schema and codec
(bgp-fresh-host-source-v1) are unchanged, only the system prompt and the A2
payload detail differ.
"""
from . import bgp_patch_acceptance as admission
from .bgp_plan import PlanError, unique_json

VERSION = 'fresh-choice-atomic-prepost-v2'
BGP_PROMPT = 'bgp-fresh-host-source-v2'
UNDEFINED = 'Undefined policy ID'

# Written into every v2 manifest so a 7B/dev artifact is never read as the
# proposal's 4B commitment or compared directly with the primary run.
PROPOSAL_MODEL = 'qwen3:4b-instruct-2507-q4_K_M'
PROPOSAL_CONTEXT = 4096


def commitment_scope(model, context):
    return {
        'commitment': 'extension_not_primary',
        'proposal_model': PROPOSAL_MODEL, 'proposal_context': PROPOSAL_CONTEXT,
        'manifest_model': model, 'manifest_context': context,
        'primary_actual_context': 8192,
        'claim': 'development diagnostic only; not the proposal 4B commitment; '
                 'not directly comparable with the primary run',
        'evaluation_use': 'none; no version selection by the 24 evaluation cases',
    }


def request_hash(payload):
    """Same definition as the recorded `messages_sha256`."""
    return admission.ir_hash(payload['messages'])


def repeated_request(trial, request_sha256):
    """Earlier round of this trajectory that sent this exact request, or None.

    Per-trajectory and method-neutral: A1 and A2 are judged on their own
    payloads, and the rule never reads the total repair budget.
    """
    for row in trial['records']:
        if row.get('messages_sha256') == request_sha256:
            return {'round': row['round'], 'messages_sha256': request_sha256}
    return None


def undefined_bindings(last_text):
    """Policy IDs bound by a rejected wire but absent from its own policies."""
    try:
        wire = unique_json(last_text)
        declared = [p['id'] for p in wire['policies']]
        known = set(declared) | {'none'}
        found = []
        for i, device in enumerate(wire['devices']):
            for j, peer in enumerate(device['peers']):
                for direction in ('import', 'export'):
                    if peer[direction] not in known:
                        found.append({'path': f'$.devices.{i}.peers.{j}.{direction}',
                                      'value': peer[direction]})
    except (PlanError, ValueError, KeyError, TypeError):
        return None
    return {'declared_policy_ids': declared, 'undefined_bindings': found}


def enrich_rejection(rejection, last_text):
    """A2 detail for an undefined-ID codec rejection; other rejections unchanged."""
    if not rejection or rejection.get('error') != UNDEFINED:
        return rejection
    detail = undefined_bindings(last_text)
    return dict(rejection, **detail) if detail else rejection
