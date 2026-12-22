"""Versioned capacity adapter: 64 global policies, legacy per-router emitter.

No topology/oracle input or routing correction. Unreferenced definitions are
omitted only when projecting a large plan into independent router configs.
"""
from copy import deepcopy
from .bgp_plan import schema as plan_schema, validate as legacy_validate, render as legacy_render, PlanError, digest
from .bgp_inline_policy import schema, policy_decisions
from .bgp_inline_policy_v2 import normalize

COMPILER_VERSION = 'bgp-inline-capacity64-local-render-v3'


def validate(plan, devices):
    from jsonschema import Draft202012Validator
    contract = plan_schema(devices)
    contract['properties']['policies']['maxItems'] = 64
    errors = list(Draft202012Validator(contract).iter_errors(plan))
    if errors:
        raise PlanError(errors[0].message)
    if len({p['id'] for p in plan['policies']}) != len(plan['policies']):
        raise PlanError('Duplicate policy ID')
    if len({d['id'] for d in plan['devices']}) != len(plan['devices']) or {d['id'] for d in plan['devices']} != set(devices):
        raise PlanError('Exactly one device per public device ID required')
    # Reuse every legacy semantic check on bounded policy batches and router views.
    for i in range(0, len(plan['policies']), 8):
        legacy_validate(dict(plan, devices=[], policies=plan['policies'][i:i + 8]), set())
    for device in plan['devices']:
        references = {p[k] for p in device['peers'] for k in ('import', 'export') if p[k] != 'none'}
        local = [p for p in plan['policies'] if p['id'] in references]
        legacy_validate(dict(plan, devices=[device], policies=local), {device['id']})
    return plan


def apply(source, wire):
    from jsonschema import Draft202012Validator
    devices = {d['id'] for d in source['devices']}
    validate(source, devices)
    errors = list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    candidate = deepcopy(source)
    nodes = {d['id']: d for d in candidate['devices']}
    def lower(decisions, preferred=None):
        decisions = normalize(decisions, candidate['policies'])
        for policy in sorted(candidate['policies'], key=lambda p: p['id'] != preferred):
            if policy_decisions(policy) == decisions:
                return policy['id']
        ident = 'DP' + digest(decisions)[:24]
        if any(p['id'] == ident for p in candidate['policies']):
            raise PlanError('Policy hash collision')
        candidate['policies'].append({'id': ident, 'default': decisions['default'],
            'rules': [dict(r, id='r' + str(i + 1)) for i, r in enumerate(decisions['rules'])]})
        return ident
    for action in wire['actions']:
        node = nodes[action['device_id']]
        operation = action['op']
        if operation == 'set_asn':
            node['asn'] = action['asn']
        elif operation == 'set_originate':
            node['originate'] = deepcopy(action['prefixes'])
        elif operation == 'remove_peer':
            peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
            if peer is None:
                raise PlanError('Unknown peer ID')
            node['peers'].remove(peer)
        elif operation == 'set_peer_policy':
            peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
            if peer is None:
                raise PlanError('Unknown peer ID')
            direction = action['direction']
            peer[direction] = lower(action['policy'], peer[direction])
        elif operation == 'put_peer':
            wire_peer = action['peer']
            peer = {k: wire_peer[k] for k in ('id', 'address', 'remote_as', 'ipv4')}
            for direction in ('import', 'export'):
                peer[direction] = lower(wire_peer[direction + '_policy'])
            index = next((i for i, p in enumerate(node['peers']) if p['id'] == peer['id']), None)
            if index is None:
                node['peers'].append(peer)
            else:
                node['peers'][index] = peer
    validate(candidate, devices)
    return candidate


def render(plan, base):
    validate(plan, base)
    if len(plan['policies']) <= 8:
        return legacy_render(plan, base)
    result = {}
    for device in plan['devices']:
        references = {p[k] for p in device['peers'] for k in ('import', 'export') if p[k] != 'none'}
        local = dict(plan, devices=[device], policies=[p for p in plan['policies'] if p['id'] in references])
        result.update(legacy_render(local, {device['id']: base[device['id']]}))
    return result
