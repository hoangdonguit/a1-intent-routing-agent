"""Public router-adjacency table derived from the topology (and the public BGP ASN list).

Pure and offline. A join of facts already present in the public input: for each router, each
router-to-router link as (own interface, own address, neighbor, neighbor address, link subnet).
`neighbor_asn` is added only when the public specification lists ASNs (eBGP cases). It reads no
oracle, reference configuration or case identity, and it does not say which neighbor a route needs.
"""
VERSION = 'adjacency-table-v1'


def table(topology, asns=None):
    kinds = {n.name: n.kind for n in topology.nodes}
    addr = topology.interfaces
    rows = {}
    for link in topology.links:
        for here, there in ((link.a, link.b), (link.b, link.a)):
            if kinds.get(here.node) != 'router' or kinds.get(there.node) != 'router':
                continue
            row = {'interface': here.interface, 'own_address': str(addr[here].ip),
                   'neighbor': there.node, 'neighbor_address': str(addr[there].ip),
                   'link_subnet': str(addr[here].network)}
            if asns and there.node in asns:
                row['neighbor_asn'] = asns[there.node]
            rows.setdefault(here.node, []).append(row)
    return {name: sorted(items, key=lambda r: r['interface']) for name, items in sorted(rows.items())}


def with_adjacency(request, topology, asns=None):
    """Copy of a model request whose user JSON gains `router_links` right after `topology`."""
    import json
    from copy import deepcopy
    out = deepcopy(request)
    body = json.loads(out['messages'][1]['content'])
    rebuilt = {}
    for key, value in body.items():
        rebuilt[key] = value
        if key == 'topology':
            rebuilt['router_links'] = table(topology, asns)
    out['messages'][1]['content'] = json.dumps(rebuilt, ensure_ascii=False, separators=(',', ':'))
    return out
