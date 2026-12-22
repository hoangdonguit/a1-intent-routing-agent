"""Exact uniform-policy folding; no model-choice or routing correction."""
from copy import deepcopy
from ipaddress import IPv4Network
from .bgp_inline_policy import apply as literal_apply, schema, policy_decisions
from .bgp_plan import PlanError

COMPILER_VERSION = 'bgp-inline-uniform-policy-fold-v2'


def normalize(policy, source_policies):
    # Validate even a redundant rule: invalid input must not disappear in folding.
    for rule in policy['rules']:
        try:
            IPv4Network(rule['prefix'], strict=True)
        except ValueError as exc:
            raise PlanError('Invalid canonical IPv4 prefix') from exc
    if any(policy_decisions(p) == policy for p in source_policies):
        return deepcopy(policy)
    if all(rule['action'] == policy['default'] for rule in policy['rules']):
        return {'rules': [], 'default': policy['default']}
    return deepcopy(policy)


def apply(source, wire):
    from jsonschema import Draft202012Validator
    errors = list(Draft202012Validator(schema({d['id'] for d in source['devices']})).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    lowered = deepcopy(wire)
    for action in lowered['actions']:
        if action['op'] == 'set_peer_policy':
            action['policy'] = normalize(action['policy'], source['policies'])
        elif action['op'] == 'put_peer':
            for direction in ('import', 'export'):
                key = direction + '_policy'
                action['peer'][key] = normalize(action['peer'][key], source['policies'])
    return literal_apply(source, lowered)
