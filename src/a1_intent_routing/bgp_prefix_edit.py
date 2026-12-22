"""Literal per-prefix originate edits; full repair schema remains available."""
from copy import deepcopy
from .bgp_rule_edit import schema as rule_schema, apply as apply_rules, VERSION as RULE_VERSION
from .bgp_inline_compiler_v3 import validate
from .bgp_plan import obj, PlanError

VERSION = 'bgp-inline-policy-actions-v4'


def schema(devices):
    value = rule_schema(devices)
    value['properties']['version']['enum'] = [VERSION]
    for name in ('remove_origin_prefix', 'add_origin_prefix'):
        value['properties']['actions']['items']['oneOf'].append(obj({
            'op': {'type': 'string', 'enum': [name]},
            'device_id': {'type': 'string', 'enum': sorted(devices)}, 'prefix': {'type': 'string'}}))
    return value


def apply(source, wire):
    from jsonschema import Draft202012Validator
    devices = {d['id'] for d in source['devices']}
    validate(source, devices)
    errors = list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    result = deepcopy(source)
    for action in wire['actions']:
        if action['op'] in ('remove_origin_prefix', 'add_origin_prefix'):
            node = next(d for d in result['devices'] if d['id'] == action['device_id'])
            prefix = action['prefix']
            if action['op'] == 'remove_origin_prefix':
                if prefix not in node['originate']:
                    raise PlanError('Prefix absent; no inferred removal')
                node['originate'].remove(prefix)
            else:
                if prefix in node['originate']:
                    raise PlanError('Duplicate originated prefix')
                node['originate'].append(prefix)
        else:
            result = apply_rules(result, {'version': RULE_VERSION, 'actions': [action]})
    validate(result, devices)
    return result
