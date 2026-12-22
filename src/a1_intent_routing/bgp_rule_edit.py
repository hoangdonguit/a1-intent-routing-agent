"""Literal peer-local rule edit; shared source policies remain untouched."""
from copy import deepcopy
from .bgp_inline_fields import schema as field_schema, apply as apply_fields, VERSION as FIELD_VERSION
from .bgp_inline_policy import policy_decisions
from .bgp_inline_compiler_v3 import apply as compile_actions, validate
from .bgp_plan import obj, PlanError

VERSION = 'bgp-inline-policy-actions-v3'


def schema(devices):
    result = field_schema(devices)
    result['properties']['version']['enum'] = [VERSION]
    result['properties']['actions']['items']['oneOf'].append(obj({
        'op': {'type': 'string', 'enum': ['set_peer_prefix_action']},
        'device_id': {'type': 'string', 'enum': sorted(devices)},
        'peer_id': {'type': 'string', 'pattern': '^[A-Za-z][A-Za-z0-9_-]{0,31}$'},
        'direction': {'type': 'string', 'enum': ['import', 'export']},
        'prefix': {'type': 'string'},
        'action': {'type': 'string', 'enum': ['permit', 'deny']}}))
    return result


def apply(source, wire):
    from jsonschema import Draft202012Validator
    devices = {d['id'] for d in source['devices']}
    validate(source, devices)
    errors = list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    candidate = deepcopy(source)
    for action in wire['actions']:
        if action['op'] != 'set_peer_prefix_action':
            candidate = apply_fields(candidate, {'version': FIELD_VERSION, 'actions': [action]})
            continue
        node = next(d for d in candidate['devices'] if d['id'] == action['device_id'])
        peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
        if peer is None or peer[action['direction']] == 'none':
            raise PlanError('Existing peer and attached policy required; no object inferred')
        policy = next(p for p in candidate['policies'] if p['id'] == peer[action['direction']])
        decisions = policy_decisions(policy)
        rule = next((r for r in decisions['rules'] if r['prefix'] == action['prefix']), None)
        if rule is None:
            raise PlanError('Existing matching rule required; no rule inserted')
        rule['action'] = action['action']
        candidate = compile_actions(candidate, {'version': 'bgp-inline-policy-actions-v1', 'actions': [{
            'op': 'set_peer_policy', 'device_id': node['id'], 'peer_id': peer['id'],
            'direction': action['direction'], 'policy': decisions}]})
    validate(candidate, devices)
    return candidate
