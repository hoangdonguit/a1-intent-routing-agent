"""Generate the M6 extension case set (multi-flow / forced-transit scenarios) on the existing topologies.

Offline, deterministic (seed 539), no LLM, no lab. Output: data/extension/ (new tree; data/benchmark and its manifest are
not touched). Case IDs: extension_<group>_NN. Scenario enumeration is mechanical (all pair/style subsets), filtered by
independent offline checks: no conflicting forwarding requirement, OSPF required paths are the unique shortest paths under
the chosen interface costs (Dijkstra written here, not taken from FRR/Batfish), and no public scenario duplicates one in
data/benchmark. References are UNVERIFIED drafts until reference/fault controls pass the real tools (lab needs sudo).
New topologies are NOT generated: they would need a new Containerlab definition and lab runner.
"""
import argparse, heapq, itertools, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_benchmark as bb  # helpers only: traffic(), references(), six_topology()

OUT = ROOT / 'data/extension'
SEED = 539
PER_GROUP = 8
SOURCE = 'operator-authored scenario table, independent of model outputs'
PAIRS = [('H1', 'H2'), ('H1', 'H3'), ('H2', 'H3')]


def router(host):
    return 'R' + host[1:]


def flow(pair, style):
    a, b = pair
    ra, rb = router(a), router(b)
    if style == 'direct':
        return [a, ra, rb, b]
    third = ({'R1', 'R2', 'R3'} - {ra, rb}).pop()
    return [a, ra, third, rb, b]


def both(path):
    return [path, list(reversed(path))]


def consistent(paths):
    need = {}
    for path in paths:
        for src, dst in zip(path[1:-2], path[2:-1]):
            if need.setdefault((src, path[-1]), dst) != dst:
                return False
    return True


def fingerprint(group, spec):
    return (group, json.dumps({k: v for k, v in spec.items() if k not in ('case_id', 'source', 'schema_version')}, sort_keys=True))


def existing_fingerprints():
    seen = set()
    for f in (ROOT / 'data/benchmark').glob('*/*/public.json'):
        j = json.loads(f.read_text())
        seen.add(fingerprint(j['task_group'], j['specification']))
    return seen


def links_of(topology):
    ends = {}
    for l in topology['links']:
        a, b = l['a'], l['b']
        if a['node'].startswith('R') and b['node'].startswith('R'):
            ends[frozenset((a['node'], b['node']))] = (a, b)
    return ends


def shortest_unique(path_nodes, costs, routers):
    """True if `path_nodes` routers form the unique minimum-cost route between its end routers."""
    src, dst = path_nodes[0], path_nodes[-1]
    best = {n: (float('inf'), 0) for n in routers}
    best[src] = (0, 1)
    heap = [(0, src)]
    while heap:
        d, n = heapq.heappop(heap)
        if d > best[n][0]:
            continue
        for m in routers:
            c = costs.get(frozenset((n, m)))
            if c is None:
                continue
            nd = d + c
            if nd < best[m][0]:
                best[m] = (nd, best[n][1]); heapq.heappush(heap, (nd, m))
            elif nd == best[m][0]:
                best[m] = (nd, best[m][1] + best[n][1])
    walk = sum(costs[frozenset(p)] for p in zip(path_nodes, path_nodes[1:]))
    return best[dst] == (walk, 1)


def ospf_costs(paths, topology):
    pairs = list(links_of(topology))
    routers = ['R1', 'R2', 'R3']
    for combo in itertools.product((10, 100), repeat=len(pairs)):
        costs = dict(zip(pairs, combo))
        if all(shortest_unique(p[1:-1], costs, routers) for p in paths):
            return costs
    return None


def triangle_scenarios(kind):
    """Yield lists of (pair, style) choices."""
    for size in (2, 3):
        for pairs in itertools.combinations(PAIRS, size):
            for styles in itertools.product(('direct', 'via'), repeat=size):
                yield list(zip(pairs, styles))


def ebgp_scenarios():
    for pair in PAIRS:
        third = ({'H1', 'H2', 'H3'} - set(pair)).pop()
        for denied in ([], [third]):
            for direction in ('both', 'forward', 'reverse'):
                yield pair, denied, direction


def phrases(spec):
    out = []
    regression = set(spec.get('regression_indices', []))
    for n, c in enumerate(spec['traffic']):
        text = ('Giữ kết nối nền ' if n in regression else 'Yêu cầu kết nối ') + c['source']['node'] + ' (' + c['source']['ip'] + ') tới ' + c['destination']['node'] + ' (' + c['destination']['ip'] + ')'
        if c['required_path']:
            text += '; mọi đường chuyển tiếp khả dụng phải đi đúng chuỗi ' + ' → '.join(c['required_path'])
        out.append(text + '.')
    out.append('Chỉ dùng ' + ', '.join(spec['allowed_protocols']) + '; giữ nguyên địa chỉ interface và gateway host, chỉ sửa định tuyến.')
    if 'ospf' in spec:
        out.append('OSPF area 0.0.0.0, quảng bá tất cả LAN, interface nối host passive, các router học LAN xa bằng OSPF.')
    if 'bgp' in spec:
        out.append('Thiết lập phiên eBGP IPv4 ở cả hai đầu của mọi link router–router có ASN khác nhau trong topology, dùng ASN cố định được cung cấp riêng; quảng bá LAN H1/H2/H3.')
        out.append('Mọi router khác phải học các LAN được phép bằng BGP; prefix bị cấm export không được học qua BGP.')
        if spec['bgp']['deny_export_hosts']:
            out.append('Không export prefix LAN của ' + ','.join(spec['bgp']['deny_export_hosts']) + ' qua bất kỳ phiên eBGP nào.')
    return ' '.join(out)


def build_case(group, cid, scenario, triangle, six):
    protocol = {'ospf': 'ospf', 'ebgp_prefix': 'bgp'}.get(group, 'static')
    spec = {'schema_version': 2, 'case_id': cid, 'allowed_protocols': [protocol], 'traffic': [], 'protocol_requirements': [],
            'mutable': ['routing'], 'fixed': ['interface_addressing', 'host_gateway'], 'source': SOURCE}
    design = {}
    topo = triangle
    if group in ('static', 'ospf'):
        paths = [p for pair, style in scenario for p in both(flow(pair, style))]
        spec['traffic'] = [bb.traffic(p) for p in paths]
    elif group == 'path_regression':
        (primary, regressions) = scenario
        paths = [p for pair, style in primary for p in both(flow(pair, style))]
        reg = [p for pair, style in regressions for p in both(flow(pair, style))]
        spec['traffic'] = [bb.traffic(p) for p in paths + reg]
        spec['regression_indices'] = list(range(len(paths), len(paths) + len(reg)))
        paths = paths + reg
    else:
        topo = six
        pair, denied, direction = scenario
        paths = [list(pair), list(reversed(pair))]
        if direction == 'forward':
            paths = paths[:1]
        elif direction == 'reverse':
            paths = paths[1:]
        spec['traffic'] = [bb.traffic(p) for p in paths]
        for c in spec['traffic']:
            c['required_path'] = []
        spec['bgp'] = {'asns': {f'R{i}': 65000 + i for i in range(1, 7)}, 'advertise_hosts': ['H1', 'H2', 'H3'],
                       'deny_export_hosts': denied, 'required_remote_protocol': 'bgp',
                       'peering_scope': 'all_inter_as_router_links', 'peering_endpoints': 'both_ends'}
        design['prefix_checks'] = [{'node': f'R{i}', 'prefix': f'192.168.{h[1:]}.0/24', 'present': h not in denied, 'protocol': 'bgp'}
                                   for i in range(1, 7) for h in ['H1', 'H2', 'H3'] if (i, h) not in ((1, 'H1'), (4, 'H2'), (6, 'H3'))]
    if group == 'ospf':
        costs = ospf_costs(paths, triangle)
        link = links_of(triangle)
        table = {n['name']: {i['name']: 10 for i in n['interfaces']} for n in triangle['nodes'] if n['kind'] == 'router'}
        for key, (a, b) in link.items():
            for e in (a, b):
                table[e['node']][e['interface']] = costs[key]
        design['ospf_interface_costs'] = table
        spec['ospf'] = {'area': '0.0.0.0', 'passive_host_interfaces': True, 'advertise_all_lans': True}
        spec['protocol_requirements'] = [{'protocol': 'ospf', 'scope': 'remote_lans'}]
    regression = set(spec.get('regression_indices', []))
    oracle = {'case_id': cid, 'checks': [c for i, c in enumerate(spec['traffic']) if i not in regression],
              'regression_checks': [c for i, c in enumerate(spec['traffic']) if i in regression], 'routing_checks': []}
    if group == 'ebgp_prefix':
        oracle['prefix_checks'] = design['prefix_checks']
    if group == 'ospf':
        address = {(n['name'], i['name']): i['ipv4'].split('/')[0] for n in topo['nodes'] for i in n['interfaces']}
        peers = {(a['node'], b['node']): address[b['node'], b['interface']] for l in topo['links'] for a, b in ((l['a'], l['b']), (l['b'], l['a']))}
        for c in spec['traffic']:
            p = c['required_path']
            oracle['routing_checks'].append({'node': p[1], 'protocol': 'ospf', 'prefix': '192.168.' + p[-1][1:] + '.0/24', 'next_hop': peers[p[1], p[2]], 'area': '0.0.0.0'})
        oracle['prefix_checks'] = [{'node': 'R' + str(i), 'prefix': '192.168.' + str(j) + '.0/24', 'present': True, 'protocol': 'ospf'} for i in (1, 2, 3) for j in (1, 2, 3) if i != j]
    base, solution = bb.references(topo, spec, design)
    return spec, oracle, design, base, solution, topo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit('Preserve existing output; select a new --out')
    triangle = json.loads((ROOT / 'topologies/triangle3.json').read_text())
    six = json.loads((ROOT / 'topologies/sixrouter.json').read_text())
    seen = existing_fingerprints()
    rng = random.Random(SEED)
    candidates = {'static': list(triangle_scenarios('static')), 'ospf': list(triangle_scenarios('ospf')), 'ebgp_prefix': list(ebgp_scenarios()),
                  'path_regression': []}
    for primary in triangle_scenarios('path'):
        if len(primary) == 2 and any(s == 'via' for _, s in primary):
            rest = [p for p in PAIRS if p not in [q for q, _ in primary]]
            candidates['path_regression'] += [(primary, [(q, 'direct') for q in rest])]
    for pair in PAIRS:
        others = [p for p in PAIRS if p != pair]
        candidates['path_regression'] += [([(pair, 'via')], [(q, 'direct') for q in others]), ([(pair, 'via')], [(others[0], 'direct')]), ([(pair, 'via')], [(others[1], 'direct')])]
    entries = []
    for group, options in candidates.items():
        rng.shuffle(options)
        accepted = 0
        for scenario in options:
            if accepted == PER_GROUP:
                break
            cid = f'extension_{group}_{accepted + 1:02d}'
            try:
                if group in ('static', 'ospf'):
                    if not consistent([p for pair, style in scenario for p in both(flow(pair, style))]):
                        continue
                    if group == 'ospf' and ospf_costs([p for pair, style in scenario for p in both(flow(pair, style))], triangle) is None:
                        continue
                if group == 'path_regression':
                    allp = [p for pair, style in scenario[0] + scenario[1] for p in both(flow(pair, style))]
                    if not consistent(allp):
                        continue
                spec, oracle, design, base, solution, topo = build_case(group, cid, scenario, triangle, six)
            except (KeyError, TypeError):
                continue
            fp = fingerprint(group, spec)
            if fp in seen:
                continue
            seen.add(fp)
            accepted += 1
            directory = out / cid
            def save(p, v):
                p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n')
            save(directory / 'public.json', {'case_id': cid, 'split': 'extension', 'task_group': group,
                                              'topology': str(Path('../../..') / 'topologies' / f'{topo["topology_id"]}.json'),
                                              'intent_vi': phrases(spec), 'specification': spec})
            save(directory / 'oracle.json', oracle)
            if design:
                save(directory / 'reference-design.json', design)
            for phase, configs in (('base', base), ('reference', solution)):
                for n, text in configs.items():
                    p = directory / phase / f'{n}.conf'; p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text('! UNVERIFIED draft reference; independent of LLM and B0\n' + text)
            entries.append({'case_id': cid, 'split': 'extension', 'task_group': group, 'path': str(directory.relative_to(ROOT)) if directory.is_relative_to(ROOT) else str(directory), 'reference_status': 'UNVERIFIED',
                            'flows': len(spec['traffic']), 'regression_flows': len(spec.get('regression_indices', []))})
        if accepted < PER_GROUP:
            print(f'warning: {group} produced {accepted}/{PER_GROUP}', file=sys.stderr)
    (out / 'manifest.json').write_text(json.dumps({'schema_version': 2, 'seed': SEED, 'kind': 'extension (M6), not part of the 32-case benchmark',
                                                   'topologies': ['triangle3', 'sixrouter'], 'entries': entries}, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'cases': len(entries), 'out': str(out)}))


if __name__ == '__main__':
    main()
