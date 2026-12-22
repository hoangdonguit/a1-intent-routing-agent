"""Physical endpoint view derived solely from public topology data."""
from copy import deepcopy


def router_endpoint_view(topology):
    nodes = {n['name']: n for n in topology['nodes']}
    interfaces = {(n['name'], i['name']): i['ipv4']
                  for n in topology['nodes'] for i in n['interfaces']}
    rows = {n['name']: [] for n in topology['nodes'] if n['kind'] == 'router'}
    for link in topology['links']:
        a, b = link['a'], link['b']
        for local, remote in ((a, b), (b, a)):
            if nodes[local['node']]['kind'] == 'router':
                rows[local['node']].append({
                    'local_interface': local['interface'],
                    'local_ipv4': interfaces[local['node'], local['interface']],
                    'remote_node': remote['node'],
                    'remote_interface': remote['interface'],
                    'remote_ipv4': interfaces[remote['node'], remote['interface']]})
    result = deepcopy(topology)
    del result['links']
    result['physical_links_by_router'] = rows
    # Every original physical edge must remain reconstructible, including hosts.
    original = {frozenset(((x['a']['node'], x['a']['interface']),
                           (x['b']['node'], x['b']['interface']))) for x in topology['links']}
    represented = {frozenset(((router, row['local_interface']),
                             (row['remote_node'], row['remote_interface'])))
                   for router, links in rows.items() for row in links}
    if original != represented or len(original) != len(topology['links']):
        raise ValueError('Physical edges lost or duplicated in topology view')
    return result


def bgp_peer_view(topology, fixed_asns):
    """Label public physical endpoints; do not derive routes or policy decisions."""
    from ipaddress import IPv4Interface
    result = router_endpoint_view(topology)
    routers = {n['name'] for n in topology['nodes'] if n['kind'] == 'router'}
    if set(fixed_asns) != routers:
        raise ValueError('Fixed ASNs must cover exactly the public routers')
    peers = {}
    for router, links in result['physical_links_by_router'].items():
        peers[router] = []
        local_addresses = {str(IPv4Interface(r['local_ipv4']).ip) for r in links}
        for row in links:
            remote = row['remote_node']
            if remote not in routers or fixed_asns[remote] == fixed_asns[router]:
                continue
            address = str(IPv4Interface(row['remote_ipv4']).ip)
            if address in local_addresses:
                raise ValueError('Remote peer address is local to '+router)
            peers[router].append({'remote_node': remote, 'neighbor_address': address,
                                  'remote_as': fixed_asns[remote]})
    result['inter_as_physical_peers'] = peers
    return result


def bgp_host_lan_view(topology, fixed_asns):
    """Expose directly attached host LANs from public physical data only."""
    from ipaddress import IPv4Interface
    result = bgp_peer_view(topology, fixed_asns)
    kinds = {n['name']: n['kind'] for n in topology['nodes']}
    lans = {}
    for router, links in result['physical_links_by_router'].items():
        lans[router] = []
        for row in links:
            if kinds[row['remote_node']] != 'host':
                continue
            local = IPv4Interface(row['local_ipv4'])
            remote = IPv4Interface(row['remote_ipv4'])
            if local.network != remote.network:
                raise ValueError('Host attachment subnet mismatch')
            lans[router].append({'host': row['remote_node'], 'network': str(local.network),
                                 'local_interface': row['local_interface']})
    result['directly_connected_host_lans'] = lans
    return result
