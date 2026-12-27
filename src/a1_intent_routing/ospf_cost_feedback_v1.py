"""A2 OSPF cost-mechanism findings (hạng mục 3, docs/GIAO_THUC_PHU_LUC_1f.md).

Pure and offline. Inputs: the candidate configs, the public topology and the public traffic list (required_path of each
flow). No oracle, no reference config, no case identity, no verifier verdict is used. For every flow it reads the
candidate's own OSPF setup (which router-link interfaces run OSPF, their ip ospf cost, default 10) and compares the total
cost of the required router path with every other loop-free router path between the same two routers. A flow is reported
only when the required path is not the unique strictly cheapest one (cheaper or equal alternatives = wrong path or
multipath), or when a link of the required path does not run OSPF. Each hop names the sending router, its outgoing
interface, the cost, and the other required flows that leave through the same interface. It does not write the fix and
is not a grader: pass/fail stays with the official evaluator.
"""
from ipaddress import IPv4Address, IPv4Network
import re

VERSION = 'ospf-cost-constraints-v1'
DEFAULT_COST = 10
RULE = ('OSPF forwards along the lowest total of outgoing-interface costs (interface without ip ospf cost = 10); '
        'the required router path must cost strictly less than every other loop-free router path between the same '
        'two routers; equal totals give multipath')


def _parse(text):
    costs, areas, nets, passive, iface, block = {}, set(), [], set(), None, None
    for raw in text.splitlines():
        line = raw.strip()
        if not raw.startswith(' ') and line:
            block = line.split()[0] if line.split() else None
            iface = line.split()[1] if line.startswith('interface ') and len(line.split()) > 1 else None
            if line.startswith('router ospf'):
                block = 'router-ospf'
            continue
        if iface:
            m = re.match(r'ip ospf cost (\d+)$', line)
            if m:
                costs[iface] = int(m.group(1))
            if re.match(r'ip ospf area \S+', line):
                areas.add(iface)
            if line == 'ip ospf passive':
                passive.add(iface)
        elif block == 'router-ospf':
            m = re.match(r'network (\S+) area \S+', line)
            if m:
                try:
                    nets.append(IPv4Network(m.group(1), strict=False))
                except ValueError:
                    pass
            m = re.match(r'passive-interface (\S+)$', line)
            if m:
                passive.add(m.group(1))
    return {'ospf': bool(re.search(r'^router ospf', text, re.M)), 'costs': costs, 'areas': areas, 'nets': nets,
            'passive': passive}


def _enabled(conf, iface, ip):
    if not conf['ospf'] or iface in conf['passive'] or 'default' in conf['passive']:
        return False
    return iface in conf['areas'] or any(IPv4Address(ip) in n for n in conf['nets'])


def _graph(configs, topology):
    kinds = {n.name: n.kind for n in topology.nodes}
    parsed = {name: _parse(configs.get(name, '')) for name, kind in kinds.items() if kind == 'router'}
    edges = {}
    for link in topology.links:
        a, b = link.a, link.b
        if kinds.get(a.node) != 'router' or kinds.get(b.node) != 'router':
            continue
        ia, ib = topology.interfaces[a], topology.interfaces[b]
        up = _enabled(parsed[a.node], a.interface, ia.ip) and _enabled(parsed[b.node], b.interface, ib.ip)
        for here, there in ((a, b), (b, a)):
            edges[(here.node, there.node)] = {'out_interface': here.interface, 'up': up,
                                              'cost': parsed[here.node]['costs'].get(here.interface, DEFAULT_COST)}
    return kinds, parsed, edges


def _paths(edges, src, dst):
    out, stack = [], [[src]]
    while stack:
        path = stack.pop()
        if path[-1] == dst:
            out.append(path)
            continue
        for (a, b), e in sorted(edges.items()):
            if a == path[-1] and e['up'] and b not in path:
                stack.append(path + [b])
    return out


def _flows(traffic, kinds):
    out = []
    for t in traffic:
        req = t.get('required_path')
        if not (isinstance(req, list) and t.get('reachability', True)):
            continue
        routers = [n for n in req if kinds.get(n) == 'router']
        if len(routers) >= 1:
            out.append((f"{t['source']['node']}->{t['destination']['node']}", routers))
    return out


def findings(configs, topology, traffic, limit=4):
    kinds, parsed, edges = _graph(configs, topology)
    if not any(p['ospf'] for p in parsed.values()):
        return []
    flows = _flows(traffic, kinds)
    users = {}
    for name, routers in flows:
        for hop in zip(routers, routers[1:]):
            users.setdefault(hop, []).append(name)

    def hops(routers, flow):
        rows = []
        for a, b in zip(routers, routers[1:]):
            e = edges.get((a, b), {})
            rows.append({'router': a, 'out_interface': e.get('out_interface'), 'toward': b, 'cost': e.get('cost'),
                         'link_runs_ospf': e.get('up', False),
                         'required_by_other_flows': [f for f in users.get((a, b), []) if f != flow]})
        return rows

    def total(routers):
        return sum(edges[(a, b)]['cost'] for a, b in zip(routers, routers[1:]))

    out = []
    for name, routers in flows:
        if len(routers) < 2:
            continue
        broken = [(a, b) for a, b in zip(routers, routers[1:]) if not edges.get((a, b), {}).get('up')]
        obs = {'flow': name, 'required_router_path': routers, 'required_hops': hops(routers, name)}
        if broken:
            obs['required_links_not_running_ospf'] = [list(h) for h in broken]
        else:
            need = total(routers)
            alts = [p for p in _paths(edges, routers[0], routers[-1]) if p != routers and total(p) <= need]
            if not alts:
                continue
            obs['required_total_cost'] = need
            obs['alternatives_not_more_expensive'] = [
                {'router_path': p, 'total_cost': total(p), 'hops': hops(p, name)}
                for p in sorted(alts, key=lambda p: (total(p), p))]
        out.append({'tool': 'ospf_cost_check', 'device': routers[0], 'property': 'required_path_strictly_cheapest',
                    'expected': {'required_router_path': routers, 'rule': RULE}, 'observed': obs})
        if len(out) >= limit:
            break
    return out
