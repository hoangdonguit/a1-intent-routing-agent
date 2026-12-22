"""A2 findings that localize a path violation: the first router where the observed path leaves the required path.

Pure and offline. Inputs: the candidate configs, the public topology, and the verifier result of that candidate
(its expected path is the public required_path; its observed path is what lab/Batfish measured). No oracle reference
config, no case identity. For the deviating router it reports the required next node and the neighbor address on the
link toward it (a join of public topology facts), the node actually used, the candidate's own static routes for the
destination network, and, when the candidate runs OSPF, the interface costs it configured and the resulting total cost
of the required and observed router paths. It does not write the fix.
"""
from ipaddress import IPv4Address, IPv4Network
import re

VERSION = 'path-deviation-feedback-v2'
ROUTE = re.compile(r'^ip route (\S+) (\S+)')


def _kinds(topology):
    return {n.name: n.kind for n in topology.nodes}


def _link(topology, a, b):
    for link in topology.links:
        for here, there in ((link.a, link.b), (link.b, link.a)):
            if here.node == a and there.node == b:
                return here, there
    return None


def _ospf_costs(text):
    costs, iface = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if raw.startswith('interface '):
            iface = line.split()[1]
            costs.setdefault(iface, 10)
        elif not raw.startswith(' ') and line:
            iface = None if not raw.startswith('interface ') else iface
        m = re.match(r'ip ospf cost (\d+)', line)
        if iface and m:
            costs[iface] = int(m.group(1))
    return costs


def _router_cost(topology, configs, routers):
    total = 0
    for a, b in zip(routers, routers[1:]):
        link = _link(topology, a, b)
        if link is None:
            return None
        total += _ospf_costs(configs.get(a, '')).get(link[0].interface, 10)
    return total


def _observed_paths(error):
    obs = error.get('observed')
    if isinstance(obs, list) and obs and all(isinstance(x, str) for x in obs):
        return [obs]
    out = []
    if isinstance(obs, list):
        for item in obs:
            for trace in (item.get('traces', []) if isinstance(item, dict) else []):
                path = trace.get('path')
                if isinstance(path, list):
                    out.append([str(n).upper() for n in path])
    return out


def _dest_network(topology, host):
    for ep, iface in topology.interfaces.items():
        if ep.node == host:
            return iface.network
    return None


def findings(configs, topology, result, limit=3):
    kinds = _kinds(topology)
    out, seen = [], set()
    for error in result.get('errors', []):
        expected = error.get('expected')
        if not (isinstance(expected, list) and expected and str(error.get('property', '')).endswith('path')):
            continue
        for observed in _observed_paths(error):
            if observed == expected:
                continue
            i = 0
            while i + 1 < min(len(expected), len(observed)) and expected[i + 1] == observed[i + 1]:
                i += 1
            device = expected[i] if i < len(expected) else None
            if kinds.get(device) != 'router' or i + 1 >= len(expected):
                continue
            want = expected[i + 1]
            used = observed[i + 1] if i + 1 < len(observed) else None
            net = _dest_network(topology, expected[-1])
            key = (device, str(net), want)
            if key in seen:
                continue
            seen.add(key)
            link = _link(topology, device, want)
            exp = {'next_node': want, 'rule': 'forward toward the next node of required_path, and only there'}
            if link:
                exp.update(out_interface=link[0].interface, next_hop_address=str(topology.interfaces[link[1]].ip))
            obs = {'required_path': expected, 'observed_path': observed, 'next_node_used': used,
                   'destination_network': str(net) if net else None}
            text = configs.get(device, '')
            if net is not None:
                routes = []
                for line in text.splitlines():
                    m = ROUTE.match(line.strip())
                    if m:
                        try:
                            if IPv4Network(m.group(1), strict=False).overlaps(net):
                                routes.append(line.strip())
                        except ValueError:
                            pass
                obs['static_routes_for_destination'] = routes
            if 'router ospf' in text:
                routers = lambda p: [n for n in p if kinds.get(n) == 'router']
                obs['ospf_interface_costs'] = _ospf_costs(text)
                obs['ospf_total_cost_required_path'] = _router_cost(topology, configs, routers(expected))
                obs['ospf_total_cost_observed_path'] = _router_cost(topology, configs, routers(observed))
            out.append({'tool': 'path_deviation', 'device': device, 'property': 'first_deviation_from_required_path',
                        'expected': exp, 'observed': obs})
            if len(out) >= limit:
                return out
    return out
