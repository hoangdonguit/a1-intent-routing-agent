import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing import ospf_cost_feedback_v1 as cost  # noqa: E402
from a1_intent_routing.benchmark import load_public  # noqa: E402


def conf(name, ifaces, costs=None, passive=()):
    costs = costs or {}
    out = [f'hostname {name}']
    for iface, ip in ifaces:
        out += [f'interface {iface}', f' ip address {ip}'] + ([f' ip ospf cost {costs[iface]}'] if iface in costs else []) + ['exit']
    out.append('router ospf')
    out += [f' network {ip} area 0.0.0.0' for _, ip in ifaces]
    out += [f' passive-interface {p}' for p in passive]
    return '\n'.join(out + ['exit', ''])


def flow(src, dst, path):
    return {'source': {'node': src}, 'destination': {'node': dst}, 'reachability': True, 'required_path': path}


class OspfCostTest(unittest.TestCase):
    def setUp(self):
        _, _, self.topo, _ = load_public(ROOT, 'dev_static_01', 'dev')  # triangle3, dev only
        ifs = {n.name: [(i.name, str(i.ipv4)) for i in n.interfaces] for n in self.topo.nodes if n.kind == 'router'}
        self.ifs = ifs
        self.traffic = [flow('H1', 'H2', ['H1', 'R1', 'R3', 'R2', 'H2']), flow('H2', 'H1', ['H2', 'R2', 'R3', 'R1', 'H1'])]

    def link_iface(self, a, b):
        for link in self.topo.links:
            for x, y in ((link.a, link.b), (link.b, link.a)):
                if x.node == a and y.node == b:
                    return x.interface

    def configs(self, costs):
        lan = {r: [i for i, _ in v if not any(i == self.link_iface(r, o) for o in ('R1', 'R2', 'R3') if o != r)]
               for r, v in self.ifs.items()}
        return {r: conf(r, v, costs.get(r), lan[r]) for r, v in self.ifs.items()}

    def test_default_costs_flag_both_detours(self):
        out = cost.findings(self.configs({}), self.topo, self.traffic)
        self.assertEqual([f['observed']['flow'] for f in out], ['H1->H2', 'H2->H1'])
        alt = out[0]['observed']['alternatives_not_more_expensive'][0]
        self.assertEqual((alt['router_path'], alt['total_cost'], out[0]['observed']['required_total_cost']), (['R1', 'R2'], 10, 20))

    def test_one_direction_fixed_other_reported_with_shared_hop(self):
        c = {'R1': {self.link_iface('R1', 'R3'): 1}, 'R3': {self.link_iface('R3', 'R2'): 1}}
        out = cost.findings(self.configs(c), self.topo, self.traffic)
        self.assertEqual([f['observed']['flow'] for f in out], ['H2->H1'])

    def test_strictly_cheapest_reports_nothing(self):
        c = {r: {self.link_iface(r, o): 50 for o in ('R1', 'R2') if o != r} for r in ('R1', 'R2')}
        c['R1'][self.link_iface('R1', 'R3')] = 1
        c['R2'][self.link_iface('R2', 'R3')] = 1
        self.assertEqual(cost.findings(self.configs(c), self.topo, self.traffic), [])

    def test_equal_cost_is_reported(self):
        c = {r: {self.link_iface(r, o): 20 for o in ('R1', 'R2') if o != r} for r in ('R1', 'R2')}
        out = cost.findings(self.configs(c), self.topo, self.traffic)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]['observed']['alternatives_not_more_expensive'][0]['total_cost'], 20)

    def test_passive_link_breaks_required_path(self):
        cf = self.configs({})
        cf['R3'] = cf['R3'].replace('router ospf\n', f"router ospf\n passive-interface {self.link_iface('R3', 'R2')}\n")
        out = cost.findings(cf, self.topo, self.traffic)
        self.assertEqual(out[0]['observed']['required_links_not_running_ospf'], [['R3', 'R2']])

    def test_no_ospf_no_findings(self):
        self.assertEqual(cost.findings({'R1': 'hostname R1\n'}, self.topo, self.traffic), [])


if __name__ == '__main__':
    unittest.main()
