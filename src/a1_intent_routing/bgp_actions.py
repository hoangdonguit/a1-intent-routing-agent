"""Atomic, literal BGP edits by ID. No topology, intent, oracle, or defaults."""
from copy import deepcopy
from .bgp_plan import obj, schema as plan_schema, validate, PlanError

VERSION = 'bgp-actions-v1'


def schema(devices):
    plan = plan_schema(devices)
    device = plan['properties']['devices']['items']
    fields = device['properties']
    ident = {'type': 'string', 'pattern': '^[A-Za-z][A-Za-z0-9_-]{0,31}$'}
    node = fields['id']
    def op(name, properties):
        return obj({'op': {'type': 'string', 'enum': [name]}, **properties})
    operations = [
        op('set_asn', {'device_id': node, 'asn': fields['asn']}),
        op('set_originate', {'device_id': node, 'prefixes': fields['originate']}),
        op('put_peer', {'device_id': node, 'peer': fields['peers']['items']}),
        op('remove_peer', {'device_id': node, 'peer_id': ident}),
        op('set_binding', {'device_id': node, 'peer_id': ident,
                          'direction': {'type': 'string', 'enum': ['import', 'export']},
                          'policy_id': {'type': 'string'}}),
        op('put_policy', {'policy': plan['properties']['policies']['items']}),
        op('remove_policy', {'policy_id': ident}),
    ]
    return obj({'version': {'type': 'string', 'enum': [VERSION]},
                'actions': {'type': 'array', 'maxItems': 24, 'items': {'oneOf': operations}}})


def apply(source, update):
    from jsonschema import Draft202012Validator
    devices = {d['id'] for d in source['devices']}
    validate(source, devices)
    errors = list(Draft202012Validator(schema(devices)).iter_errors(update))
    if errors:
        raise PlanError(errors[0].message)
    candidate = deepcopy(source)
    by_id = {d['id']: d for d in candidate['devices']}
    def replace_or_append(rows, item):
        for index, old in enumerate(rows):
            if old['id'] == item['id']:
                rows[index] = deepcopy(item)
                return
        rows.append(deepcopy(item))
    def remove(rows, ident):
        for index, item in enumerate(rows):
            if item['id'] == ident:
                rows.pop(index)
                return
        raise PlanError('Cannot remove missing object ID: ' + ident)
    for action in update['actions']:
        operation = action['op']
        node = by_id.get(action.get('device_id'))
        if operation == 'set_asn':
            node['asn'] = action['asn']
        elif operation == 'set_originate':
            node['originate'] = deepcopy(action['prefixes'])
        elif operation == 'put_peer':
            replace_or_append(node['peers'], action['peer'])
        elif operation == 'remove_peer':
            remove(node['peers'], action['peer_id'])
        elif operation == 'set_binding':
            peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
            if peer is None:
                raise PlanError('Unknown peer ID: ' + action['peer_id'])
            peer[action['direction']] = action['policy_id']
        elif operation == 'put_policy':
            replace_or_append(candidate['policies'], action['policy'])
        elif operation == 'remove_policy':
            remove(candidate['policies'], action['policy_id'])
    validate(candidate, devices)
    return candidate
