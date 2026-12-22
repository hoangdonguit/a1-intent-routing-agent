"""Explicit peer-local policy decisions lowered to the existing BGP IR/renderer."""
from copy import deepcopy
from .bgp_plan import obj, schema as plan_schema, validate, digest, PlanError
from .bgp_actions import apply as apply_actions, VERSION as ACTION_VERSION

VERSION = 'bgp-inline-policy-actions-v1'


def schema(devices):
    fields = plan_schema(devices)['properties']['devices']['items']['properties']
    ident = {'type': 'string', 'pattern': '^[A-Za-z][A-Za-z0-9_-]{0,31}$'}
    policy = obj({'rules': {'type': 'array', 'maxItems': 8, 'items': obj({
        'prefix': {'type': 'string'}, 'action': {'type': 'string', 'enum': ['permit', 'deny']}})},
        'default': {'type': 'string', 'enum': ['permit', 'deny']}})
    peer = obj({'id': ident, 'address': {'type': 'string'},
                'remote_as': fields['asn'], 'ipv4': {'type': 'boolean'},
                'import_policy': policy, 'export_policy': policy})
    def op(name, properties):
        return obj({'op': {'type': 'string', 'enum': [name]}, **properties})
    return obj({'version': {'type': 'string', 'enum': [VERSION]}, 'actions': {
        'type': 'array', 'maxItems': 24, 'items': {'oneOf': [
            op('set_asn', {'device_id': fields['id'], 'asn': fields['asn']}),
            op('set_originate', {'device_id': fields['id'], 'prefixes': fields['originate']}),
            op('remove_peer', {'device_id': fields['id'], 'peer_id': ident}),
            op('put_peer', {'device_id': fields['id'], 'peer': peer}),
            op('set_peer_policy', {'device_id': fields['id'], 'peer_id': ident,
               'direction': {'type': 'string', 'enum': ['import', 'export']}, 'policy': policy}),
        ]}}})


def policy_decisions(policy):
    return {'rules': [{k: r[k] for k in ('prefix', 'action')} for r in policy['rules']],
            'default': policy['default']}


def resolved_view(plan, profile):
    from .bgp_public_precheck import PROFILE
    if profile != PROFILE:
        raise PlanError('Unattached policy semantics require calibrated profile')
    validate(plan, {d['id'] for d in plan['devices']})
    policies = {p['id']: p for p in plan['policies']}
    result = {'devices': []}
    for device in plan['devices']:
        row = {k: deepcopy(device[k]) for k in ('id', 'asn', 'originate')}
        row['peers'] = []
        for peer in device['peers']:
            item = {k: peer[k] for k in ('id', 'address', 'remote_as', 'ipv4')}
            for direction in ('import', 'export'):
                item[direction + '_policy'] = ({'rules': [], 'default': 'deny'} if peer[direction] == 'none'
                    else policy_decisions(policies[peer[direction]]))
            row['peers'].append(item)
        result['devices'].append(row)
    return result


def apply(source, wire):
    from jsonschema import Draft202012Validator
    devices = {d['id'] for d in source['devices']}
    validate(source, devices)
    errors = list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:
        raise PlanError(errors[0].message)
    current = deepcopy(source)
    def lower_policy(decisions, preferred=None):
        # Reuse only exact model-chosen ordered semantics, never intent-based matching.
        options = sorted(current['policies'], key=lambda p: p['id'] != preferred)
        for policy in options:
            if policy_decisions(policy) == decisions:
                return policy['id'], []
        ident = 'DP' + digest(decisions)[:24]
        if any(p['id'] == ident for p in current['policies']):
            raise PlanError('Generated policy ID collision')
        policy = {'id': ident, 'default': decisions['default'],
                  'rules': [dict(rule, id='r' + str(i + 1)) for i, rule in enumerate(decisions['rules'])]}
        return ident, [{'op': 'put_policy', 'policy': policy}]
    for action in wire['actions']:
        operation = action['op']
        node = next(d for d in current['devices'] if d['id'] == action['device_id'])
        if operation == 'set_peer_policy':
            peer = next((p for p in node['peers'] if p['id'] == action['peer_id']), None)
            if peer is None:
                raise PlanError('Unknown peer ID; no peer inferred')
            direction = action['direction']
            ident, additions = lower_policy(action['policy'], peer[direction])
            lowered = additions + [{'op': 'set_binding', 'device_id': node['id'],
                       'peer_id': peer['id'], 'direction': direction, 'policy_id': ident}]
        elif operation == 'put_peer':
            peer = action['peer']
            # Materialize one chosen policy at a time, to share identical decisions.
            lowered_peer = {k: peer[k] for k in ('id', 'address', 'remote_as', 'ipv4')}
            for direction in ('import', 'export'):
                ident, additions = lower_policy(peer[direction + '_policy'])
                if additions:
                    current = apply_actions(current, {'version': ACTION_VERSION, 'actions': additions})
                lowered_peer[direction] = ident
            lowered = [{'op': 'put_peer', 'device_id': node['id'], 'peer': lowered_peer}]
        else:
            lowered = [deepcopy(action)]
        current = apply_actions(current, {'version': ACTION_VERSION, 'actions': lowered})
    validate(current, devices)
    return current


def stage(source, wire, public, topology):
    from .bgp_action_guard import RejectedTransaction, UnsupportedGuard
    from .bgp_public_precheck import audit, PROFILE
    candidate = apply(source, wire)
    report = audit(candidate, public, topology, profile=PROFILE)
    if report['status'] == 'environment_error':
        raise UnsupportedGuard('Public guard coverage unavailable')
    if report['status'] != 'pass':
        raise RejectedTransaction(report)
    return candidate, report
