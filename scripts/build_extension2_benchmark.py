"""Generate the extension-2 case set (hạng mục 5, docs/GIAO_THUC_PHU_LUC_1h.md). Offline, deterministic (seed 539), no LLM,
no lab. Output: data/extension2/ (new tree; data/benchmark and data/extension are not touched).

- extension_six_static_NN / extension_six_path_NN: static and path_regression on the six-router topology (ring R1..R6 plus
  chord R2-R5; hosts on R1/R4/R6), which no static/path case has used so far. Required paths are loop-free router paths of
  at most 5 routers, chosen per host pair by the seeded RNG; forward and reverse use the same routers. Scenarios with
  conflicting next hops are rejected. Path_regression: 1-2 primary pairs not on a shortest path, the remaining pair(s)
  kept as regression flows whose routes are in the base config.
- extension_tri_ospf_NN: OSPF on triangle3 from the scenarios of scripts/build_extension_benchmark.py that no case uses yet
  (fingerprint against data/benchmark and data/extension), costs and oracle built by that script's own functions.
References are UNVERIFIED until reference/fault controls pass the real tools. OSPF on the six-router topology is not
generated: the locked evaluator supports OSPF interface checks on triangle3 only (Batfish 'unsupported', lab tester
assumes eth3 is the host interface).
"""
import argparse, itertools, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_benchmark as bb  # traffic(), references()
import build_extension_benchmark as xb  # scenarios, OSPF costs, build_case, fingerprints

OUT = ROOT / 'data/extension2'
SEED = 539
SIX_PER_GROUP = 6
SOURCE = 'operator-authored scenario table, independent of model outputs (extension-2)'
HOST_ROUTER = {'H1': 'R1', 'H2': 'R4', 'H3': 'R6'}
PAIRS = [('H1', 'H2'), ('H1', 'H3'), ('H2', 'H3')]
MAX_ROUTERS = 5


def router_graph(topo):
    adj = {}
    for l in topo['links']:
        a, b = l['a']['node'], l['b']['node']
        if a.startswith('R') and b.startswith('R'):
            adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    return adj


def simple_paths(adj, src, dst):
    out, stack = [], [[src]]
    while stack:
        p = stack.pop()
        if p[-1] == dst:
            out.append(p); continue
        if len(p) >= MAX_ROUTERS:
            continue
        for n in sorted(adj[p[-1]]):
            if n not in p:
                stack.append(p + [n])
    return sorted(out, key=lambda p: (len(p), p))


def host_path(pair, routers):
    return [pair[0], *routers, pair[1]]


def both(path):
    return [path, list(reversed(path))]


def six_spec(group, cid, primary, regression):
    paths = [p for x in primary for p in both(x)]
    reg = [p for x in regression for p in both(x)]
    spec = {'schema_version': 2, 'case_id': cid, 'allowed_protocols': ['static'], 'traffic': [bb.traffic(p) for p in paths + reg],
            'protocol_requirements': [], 'mutable': ['routing'], 'fixed': ['interface_addressing', 'host_gateway'], 'source': SOURCE}
    if group == 'path_regression':
        spec['regression_indices'] = list(range(len(paths), len(paths) + len(reg)))
    return spec, paths + reg


def save(p, v):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n')


def write_case(out, cid, group, topo, spec, oracle, design, base, solution, entries):
    d = out / cid
    save(d / 'public.json', {'case_id': cid, 'split': 'extension', 'task_group': group,
                             'topology': str(Path('../../..') / 'topologies' / f'{topo["topology_id"]}.json'),
                             'intent_vi': xb.phrases(spec), 'specification': spec})
    save(d / 'oracle.json', oracle)
    if design:
        save(d / 'reference-design.json', design)
    for phase, configs in (('base', base), ('reference', solution)):
        for n, text in configs.items():
            p = d / phase / f'{n}.conf'; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('! UNVERIFIED draft reference; independent of LLM and B0\n' + text)
    entries.append({'case_id': cid, 'split': 'extension', 'task_group': group, 'topology': topo['topology_id'],
                    'path': str(d.relative_to(ROOT)) if d.is_relative_to(ROOT) else str(d), 'reference_status': 'UNVERIFIED',
                    'flows': len(spec['traffic']), 'regression_flows': len(spec.get('regression_indices', []))})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=OUT)
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit('Preserve existing output; select a new --out')
    six = json.loads((ROOT / 'topologies/sixrouter.json').read_text())
    tri = json.loads((ROOT / 'topologies/triangle3.json').read_text())
    adj = router_graph(six)
    options = {pair: simple_paths(adj, HOST_ROUTER[pair[0]], HOST_ROUTER[pair[1]]) for pair in PAIRS}
    shortest = {pair: min(len(p) for p in ps) for pair, ps in options.items()}
    seen = xb.existing_fingerprints()
    for f in (ROOT / 'data/extension').glob('*/public.json'):
        j = json.loads(f.read_text()); seen.add(xb.fingerprint(j['task_group'], j['specification']))
    rng = random.Random(SEED)
    entries = []
    # static: 2 or 3 host pairs, each with one router path
    static = [[(pair, p) for pair, p in zip(pairs, choice)]
              for size in (2, 3) for pairs in itertools.combinations(PAIRS, size)
              for choice in itertools.product(*(options[q] for q in pairs))]
    # path_regression: primary pairs off the shortest length, remaining pairs on a shortest path as regression
    path = []
    for size in (1, 2):
        for pairs in itertools.combinations(PAIRS, size):
            rest = [q for q in PAIRS if q not in pairs]
            for choice in itertools.product(*([p for p in options[q] if len(p) > shortest[q]] for q in pairs)):
                for rchoice in itertools.product(*([p for p in options[q] if len(p) == shortest[q]] for q in rest)):
                    path.append(([(q, p) for q, p in zip(pairs, choice)], [(q, p) for q, p in zip(rest, rchoice)]))
    for group, pool, prefix in (('static', static, 'extension_six_static'), ('path_regression', path, 'extension_six_path')):
        rng.shuffle(pool)
        accepted = 0
        for sc in pool:
            if accepted == SIX_PER_GROUP:
                break
            primary, regression = (sc, []) if group == 'static' else sc
            prim = [host_path(q, p) for q, p in primary]
            reg = [host_path(q, p) for q, p in regression]
            cid = f'{prefix}_{accepted + 1:02d}'
            spec, allp = six_spec(group, cid, prim, reg)
            if not xb.consistent(allp) or xb.fingerprint(group, spec) in seen:
                continue
            seen.add(xb.fingerprint(group, spec))
            ri = set(spec.get('regression_indices', []))
            oracle = {'case_id': cid, 'checks': [c for i, c in enumerate(spec['traffic']) if i not in ri],
                      'regression_checks': [c for i, c in enumerate(spec['traffic']) if i in ri], 'routing_checks': []}
            base, solution = bb.references(six, spec, {})
            write_case(out, cid, group, six, spec, oracle, {}, base, solution, entries)
            accepted += 1
        if accepted < SIX_PER_GROUP:
            print(f'warning: {group} produced {accepted}/{SIX_PER_GROUP}', file=sys.stderr)
    # fresh triangle3 OSPF scenarios, in the generator's deterministic order
    k = 0
    for sc in xb.triangle_scenarios('ospf'):
        ps = [p for pair, st in sc for p in xb.both(xb.flow(pair, st))]
        if not xb.consistent(ps) or xb.ospf_costs(ps, tri) is None:
            continue
        cid = f'extension_tri_ospf_{k + 1:02d}'
        spec, oracle, design, base, solution, topo = xb.build_case('ospf', cid, sc, tri, six)
        if xb.fingerprint('ospf', spec) in seen:
            continue
        seen.add(xb.fingerprint('ospf', spec))
        spec['source'] = SOURCE
        write_case(out, cid, 'ospf', topo, spec, oracle, design, base, solution, entries)
        k += 1
    save(out / 'manifest.json', {'schema_version': 2, 'seed': SEED, 'kind': 'extension-2 (hạng mục 5), not part of the 32-case benchmark',
                                 'topologies': ['sixrouter', 'triangle3'], 'entries': entries})
    print(json.dumps({'cases': len(entries), 'out': str(out),
                      'by_group': {g: sum(1 for e in entries if e['task_group'] == g) for g in ('static', 'path_regression', 'ospf')}}))


if __name__ == '__main__':
    main()
