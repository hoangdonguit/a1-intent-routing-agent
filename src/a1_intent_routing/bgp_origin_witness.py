"""Coverage evidence, not a claim of universal FRR equivalence or a repair solver."""
from ipaddress import IPv4Interface
from pathlib import Path
import json
from .bgp_coverage_advisory import build

VERSION = 'bgp-origin-native-alternate-witness-v1'


def build_witness(plan, topology, result):
    advisory = json.loads(build(plan, topology, result))
    advisory.pop('instruction')
    nodes = {n.name: n for n in topology.nodes}
    reports = {r['tool']: r for r in result['reports']}
    rows = []
    for gap in advisory['coverage_advisories']:
        node, prefix = gap['device'], gap['prefix']
        check = next((c for c in reports['lab_ping_tester'].get('checks', [])
                      if c.get('device') == node and c.get('property') == 'prefix:' + prefix
                      and c.get('status') == 'pass'), None)
        if check is None:
            continue
        routes = [r for r in check.get('observed', []) if r.get('protocol') == 'bgp'
                  and r.get('selected') is True and r.get('installed') is True]
        hops = sorted({h['ip'] for r in routes for h in r.get('nexthops', [])
                       if h.get('active') is True and h.get('fib') is True and h.get('ip') not in (None, '0.0.0.0')})
        evidence = check.get('evidence', [])
        if not hops or not evidence or not all(Path(p).is_file() for p in evidence):
            continue
        others = [d['id'] for d in plan['devices'] if d['id'] != node and prefix in d['originate']
                  and prefix in {str(IPv4Interface(i.ipv4).network) for i in nodes[d['id']].interfaces}]
        if not others:
            continue
        rows.append({'device': node, 'prefix': prefix, 'native_selected_route_protocol': 'bgp',
                     'native_active_next_hops': hops, 'native_evidence': evidence,
                     'other_declared_connected_origins': others,
                     'meaning': 'Snapshot evidence of a learned route and another declared connected origin. Not a proof for every possible network state.'})
    if not rows:
        raise ValueError('No native learned-route/alternate-origin witness')
    advisory['native_alternate_origin_witnesses'] = rows
    advisory['functional_checks'] = 'syntax/scope/native lab pass; BGP01 no-export assertions not applicable'
    advisory['feedback_version'] = VERSION
    return advisory
