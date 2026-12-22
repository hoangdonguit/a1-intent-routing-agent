"""Structured A2 findings for eBGP peers whose address or remote ASN does not match any router-to-router link.

Pure and offline. Reads only the candidate's `neighbor A remote-as N` lines and the public topology/ASN table; no oracle,
reference config or case ID. A peer is flagged when its address is an address of the router itself, is not the far-end
address of any router-to-router link of that router, or its remote-as differs from the ASN of the router at that address.
The finding lists the router's own links (interface, neighbor, neighbor address, neighbor ASN), so the model can pick the
valid peer set; it does not say which link the flagged peer was meant to be. Strong hint: report it (same class as router_links).
"""
import re

VERSION = 'bgp-peer-feedback-v1'
PEER = re.compile(r'^neighbor (\d{1,3}(?:\.\d{1,3}){3}) remote-as (\d+)$')


def _links(topology, device, asns):
    kinds = {n.name: n.kind for n in topology.nodes}
    addr = topology.interfaces
    rows = []
    for link in topology.links:
        for here, there in ((link.a, link.b), (link.b, link.a)):
            if here.node == device and kinds.get(there.node) == 'router':
                rows.append({'interface': here.interface, 'neighbor': there.node,
                             'neighbor_address': str(addr[there].ip), 'neighbor_asn': asns.get(there.node)})
    return rows


def findings(configs, topology, asns):
    out = []
    for device in sorted(configs):
        links = _links(topology, device, asns)
        if not links:
            continue
        by_addr = {row['neighbor_address']: row for row in links}
        own = {str(i.ip) for e, i in topology.interfaces.items() if e.node == device}
        for number, line in enumerate(configs[device].splitlines(), 1):
            match = PEER.match(line.strip())
            if not match:
                continue
            address, remote = match.group(1), int(match.group(2))
            row = by_addr.get(address)
            if address in own:
                why = 'peer_address_is_local'
            elif row is None:
                why = 'peer_address_not_a_neighbor_address'
            elif row['neighbor_asn'] is not None and row['neighbor_asn'] != remote:
                why = 'remote_as_differs_from_neighbor_asn'
            else:
                continue
            out.append({'tool': 'peer_link_check', 'device': device, 'property': 'bgp_peer_matches_link',
                        'expected': 'each eBGP peer address is the far-end address of one router-to-router link of this '
                                    'device and its remote-as is the ASN of the router at that address',
                        'observed': {'line': number, 'statement': line.strip(), 'problem': why,
                                     'router_links': links}})
    return out
