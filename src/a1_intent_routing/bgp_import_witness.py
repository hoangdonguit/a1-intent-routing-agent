"""Candidate import-cut explanation backed by failed native prefix checks.

No claimed sender advertisement or policy-query measurement. Aggregate coverage
and disagreements are preserved; only independently observed native failures
can be eligible for this diagnostic feedback.
"""
from ipaddress import IPv4Interface
from pathlib import Path
from .bgp_public_precheck import policy_action

VERSION = 'bgp-native-prefix-import-cut-v1'


def build(plan, topology, public, result):
    reports = {r['tool']: r for r in result.get('reports', [])}
    if any(reports.get(t, {}).get('status') != 'pass' for t in ('syntax_checker', 'protocol_scope', 'bgp_export_tester')):
        raise ValueError('Require syntax/scope/export gates')
    if result.get('status') != 'environment_error' or reports.get('lab_ping_tester', {}).get('status') != 'fail':
        raise ValueError('Require recorded native candidate failure alongside retained coverage')
    bf = reports.get('batfish_verifier', {})
    environment = [e for r in reports.values() for e in r.get('errors', []) if e.get('status') == 'environment_error']
    if len(environment) != 1 or environment[0].get('property') != 'bgp_origination_coverage' or bf.get('status') != 'environment_error':
        raise ValueError('Outage/parser/other environment failures are not repairable')
    unsupported = bf.get('unsupported', [])
    if len(unsupported) != 1 or not unsupported[0].startswith('Transit/nonconnected network origination:'):
        raise ValueError('Unknown Batfish coverage')
    lab = reports['lab_ping_tester']
    convergence = next((c for c in lab.get('checks', []) if c['property'] == 'convergence'), None)
    if convergence is None or convergence['observed'].get('stable_kernel_fib') is not True:
        raise ValueError('Require stable FIB and available session observations')
    sessions = convergence['observed']['neighbors']
    nodes = {n.name: n for n in topology.nodes}
    devices = {d['id']: d for d in plan['devices']}
    disputed = {d['property_id'] for d in result.get('disagreements', [])}
    native = {(c['device'], c['property']): c for c in lab.get('checks', []) if c['status'] == 'fail'}
    paired = {(c['device'], c['property']) for c in bf.get('checks', []) if c['status'] == 'fail'}
    witnesses = []
    for host in public['specification']['bgp']['advertise_hosts']:
        prefix = str(IPv4Interface(nodes[host].interfaces[0].ipv4).network)
        origins = [d for d in plan['devices'] if prefix in d['originate']]
        if len(origins) != 1:
            continue
        origin = origins[0]['id']
        connected = {str(IPv4Interface(i.ipv4).network) for i in nodes[origin].interfaces}
        if prefix not in connected:
            continue
        expected_remote = {str(topology.interfaces[b].ip) for link in topology.links
                           for a, b in ((link.a, link.b), (link.b, link.a))
                           if a.node == origin and b.node in devices}
        origin_peers = [p for p in devices[origin]['peers'] if p['ipv4']]
        if {p['address'] for p in origin_peers} != expected_remote or any(
                policy_action(plan, p['export'], prefix) != 'permit' for p in origin_peers):
            continue
        cut = []
        for link in topology.links:
            for a, b in ((link.a, link.b), (link.b, link.a)):
                if a.node != origin or b.node not in devices:
                    continue
                local_ip = str(topology.interfaces[a].ip)
                remote_ip = str(topology.interfaces[b].ip)
                peer = next((p for p in devices[b.node]['peers'] if p['address'] == local_ip and p['ipv4']), None)
                failure = native.get((b.node, 'prefix:' + prefix))
                if peer is None or failure is None or (b.node, 'prefix:' + prefix) not in paired or b.node + ':prefix:' + prefix in disputed:
                    cut = []; break
                if failure.get('observed') != [] or failure.get('expected', {}).get('present') is not True:
                    cut = []; break
                if sessions.get(b.node, {}).get('peers', {}).get(local_ip, {}).get('state') != 'Established' or sessions.get(origin, {}).get('peers', {}).get(remote_ip, {}).get('state') != 'Established':
                    cut = []; break
                if policy_action(plan, peer['import'], prefix) != 'deny':
                    cut = []; break
                paths = failure.get('evidence', [])
                if not paths or not all(Path(p).is_file() for p in paths):
                    cut = []; break
                cut.append({'device': b.node, 'peer_id': peer['id'], 'peer_address': peer['address'],
                    'direction': 'import', 'bound_policy': peer['import'], 'ir_action': 'deny',
                    'native_observation': 'required prefix absent from receiving main RIB', 'evidence': paths})
            else:
                continue
            break
        neighbors = {b.node for link in topology.links for a, b in ((link.a, link.b), (link.b, link.a)) if a.node == origin and b.node in devices}
        if cut and {c['device'] for c in cut} == neighbors:
            witnesses.append({'prefix': prefix, 'declared_connected_origin': origin,
                              'all_direct_receiver_imports_deny': cut})
    if not witnesses:
        raise ValueError('No fully witnessed import cut')
    return {'status': 'observed_native_failure', 'feedback_version': VERSION,
            'import_cut_witnesses': witnesses,
            'coverage': 'IR import-policy decisions plus native RIB/session evidence; not advertised-routes or testRoutePolicies measurements',
            'retained_aggregate_status': result['status'], 'retained_disagreement_ids': sorted(disputed),
            'instruction': 'Repair the observed native failures while preserving public intent and already satisfied behavior. Known Batfish coverage is not asserted to be invalid FRR.'}
