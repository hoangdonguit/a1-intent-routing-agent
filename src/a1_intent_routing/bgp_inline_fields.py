"""Inline policy contract plus literal address-only peer edit, always available."""
from copy import deepcopy
from .bgp_inline_policy import schema as old_schema, policy_decisions
from .bgp_inline_compiler_v3 import apply as compile_actions, validate
from .bgp_plan import obj, PlanError

VERSION = 'bgp-inline-policy-actions-v2'


def schema(devices):
    result = old_schema(devices)
    result['properties']['version']['enum'] = [VERSION]
    result['properties']['actions']['items']['oneOf'].append(obj({
        'op': {'type': 'string', 'enum': ['set_peer_address']},
        'device_id': {'type': 'string', 'enum': sorted(devices)},
        'peer_id': {'type': 'string', 'pattern': '^[A-Za-z][A-Za-z0-9_-]{0,31}$'},
        'address': {'type': 'string'}}))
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
        if action['op'] == 'set_peer_address':
            node = next(d for d in candidate['devices'] if d['id'] == action['device_id'])
            peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
            if peer is None:
                raise PlanError('Unknown peer ID; no peer is inferred')
            peer['address'] = action['address']
        else:
            candidate = compile_actions(candidate, {'version': 'bgp-inline-policy-actions-v1', 'actions': [action]})
    validate(candidate, devices)
    return candidate


def resolved_view(plan, profile):
    from .bgp_public_precheck import PROFILE
    if profile != PROFILE:
        raise PlanError('Uncalibrated policy profile')
    validate(plan, {d['id'] for d in plan['devices']})
    policies = {p['id']: p for p in plan['policies']}
    rows = []
    for device in plan['devices']:
        row = {k: deepcopy(device[k]) for k in ('id', 'asn', 'originate')}
        row['peers'] = []
        for peer in device['peers']:
            item = {k: peer[k] for k in ('id', 'address', 'remote_as', 'ipv4')}
            for direction in ('import', 'export'):
                item[direction + '_policy'] = ({'rules': [], 'default': 'deny'} if peer[direction] == 'none'
                    else policy_decisions(policies[peer[direction]]))
            row['peers'].append(item)
        rows.append(row)
    return {'devices': rows}
