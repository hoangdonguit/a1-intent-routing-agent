"""Structured A2 findings for static routes whose next hop is not on a connected link.

Pure and offline. Reads only the candidate's `ip route` lines and the public topology
(interface addressing is fixed by the case); no oracle, reference config or case ID.
Advisory, not a verdict: passing candidates can contain such routes (redundant or
recursively resolved; measured offline on saved dev runs). A route is flagged when its next hop is an address of the router itself or lies in no
subnet connected to that router. The finding lists that router's own connected subnets
and the address on the far end of each router-to-router link, so the model can pick a
valid adjacent next hop; it does not say which one the route needs.
"""
from ipaddress import IPv4Address, IPv4Interface
import re

VERSION = 'static-next-hop-feedback-v1'
ROUTE = re.compile(r'^ip route (\S+) (\d{1,3}(?:\.\d{1,3}){3})(?:\s|$)')


def _links(topology, device):
    kinds = {n.name: n.kind for n in topology.nodes}
    addr = topology.interfaces
    rows = []
    for link in topology.links:
        for here, there in ((link.a, link.b), (link.b, link.a)):
            if here.node == device and kinds.get(there.node) == 'router':
                rows.append({'interface': here.interface, 'neighbor': there.node,
                             'neighbor_address': str(addr[there].ip)})
    return rows


def findings(configs, topology):
    out = []
    addr = topology.interfaces
    for device in sorted(configs):
        own = {e.interface: i for e, i in addr.items() if e.node == device}
        if not own:
            continue
        for number, line in enumerate(configs[device].splitlines(), 1):
            match = ROUTE.match(line.strip())
            if not match:
                continue
            try:
                hop = IPv4Address(match.group(2))
            except ValueError:
                continue
            local = any(hop == i.ip for i in own.values())
            if not local and any(hop in i.network for i in own.values()):
                continue
            out.append({'tool': 'next_hop_check', 'device': device, 'property': 'next_hop_connected',
                        'expected': 'next hop on a subnet connected to this device (an address of a directly connected '
                                    'neighbor, never of this device); an unconnected next hop is used only if another '
                                    'route resolves it, and is a common cause of no route',
                        'observed': {'line': number, 'statement': line.strip(),
                                     'next_hop_is_local_address': local,
                                     'connected_subnets': {n: str(i.network) for n, i in sorted(own.items())},
                                     'neighbor_addresses': _links(topology, device)}})
    return out
