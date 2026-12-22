"""Candidate-local explanatory facts. Never a grader, route solver or reference source."""
from ipaddress import IPv4Interface, IPv4Address
import re

VERSION = 'candidate-local-routing-facts-v1'


def routing_facts(configs, topology):
    """Expose literal candidate statements and public adjacency, not desired routes.

    A non-adjacent static next hop can be valid recursively. We report that
    distinction explicitly and never turn these facts into a pass/fail verdict.
    Policy statements are left uninterpreted (including implicit-deny semantics).
    """
    nodes = {n['name']: n for n in topology['nodes']}
    result = {}
    for device, text in configs.items():
        node = nodes[device]
        interfaces = [IPv4Interface(i['ipv4']) for i in node['interfaces']]
        static = []; policy = []; origins = []
        for number, line in enumerate(text.splitlines(), 1):
            statement = line.strip(); parts = statement.split()
            if len(parts) >= 4 and parts[:2] == ['ip', 'route']:
                try: hop = IPv4Address(parts[3])
                except ValueError: continue
                static.append({'line':number,'statement':statement,
                    'next_hop_on_public_connected_subnet':any(hop in i.network for i in interfaces),
                    'next_hop_is_local_address':any(hop == i.ip for i in interfaces)})
            if re.match(r'^(ip prefix-list |route-map |match ip address prefix-list |neighbor \S+ route-map )', statement):
                policy.append({'line':number,'statement':statement})
            if parts[:1] == ['network']:
                origins.append({'line':number,'statement':statement})
        result[device] = {'public_connected_subnets':sorted({str(i.network) for i in interfaces}),
                          'static_next_hops':static,'policy_statements':policy,'network_statements':origins}
    return {'version':VERSION,'scope':'Literal candidate plus public interface facts only; no oracle, desired routes or policy solution',
            'caution':'Non-adjacent next hops require recursive resolution; adjacency alone is not a validity test. BGP network statements need origin/route checks.',
            'devices':result}
