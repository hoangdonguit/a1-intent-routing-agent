"""Candidate-only, qualified export witnesses. Not observed advertisements."""
import json
from .bgp_plan import digest
from .bgp_public_precheck import audit, policy_action, PROFILE
from .bgp_action_guard import feedback as ordinary_feedback

VERSION = 'bgp-export-binding-witness-v1'


def feedback(method, report, plan, public, topology):
    if method not in ('A1', 'A2'):
        raise ValueError('Baseline does not receive repair feedback')
    reproduced = audit(plan, public, topology, profile=PROFILE)
    if reproduced['status'] != 'fail' or digest(reproduced) != digest(report):
        raise ValueError('Feedback must match the exact candidate public audit')
    if method == 'A1':
        return 'FAIL'
    result = json.loads(ordinary_feedback(method, report))
    prefixes = sorted({e['property'].split(':', 1)[1] for e in report['errors']
                       if e['property'].startswith('all_export_blocked:')})
    if not prefixes:
        return json.dumps(result, ensure_ascii=False, separators=(',', ':'))
    policies = {p['id']: p for p in plan['policies']}
    bindings = []
    for device in sorted(plan['devices'], key=lambda d: d['id']):
        for peer in sorted(device['peers'], key=lambda p: p['id']):
            if not peer['ipv4']:
                continue
            decisions = {}
            for prefix in prefixes:
                policy_id = peer['export']
                rule = None if policy_id == 'none' else next(
                    (r['id'] for r in policies[policy_id]['rules'] if r['prefix'] == prefix), 'default')
                decisions[prefix] = {'action': policy_action(plan, policy_id, prefix),
                                     'matched_rule': rule}
            bindings.append({'device': device['id'], 'peer_id': peer['id'],
                             'peer_address': peer['address'], 'direction': 'export',
                             'bound_policy': peer['export'], 'ir_decisions': decisions})
    result['export_witness'] = {
        'version': VERSION, 'source': 'candidate IR and calibrated traditional policy semantics',
        'coverage': 'exact-prefix ordered IR policy trace only; not actual advertisements or full verification',
        'unattached_export_semantics': 'none means no attached export policy; default deny in this pinned profile',
        'bindings': bindings}
    return json.dumps(result, ensure_ascii=False, separators=(',', ':'))
