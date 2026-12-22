"""Pinned FRR grammar probes in network-none containers; no LLM or lab reset."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.contracts import Topology
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import Evidence, syntax_checker

BASE = ('hostname Probe\nservice integrated-vtysh-config\n'
        'interface eth1\n ip address 192.0.2.1/30\n no shutdown\nexit\n'
        'interface eth2\n ip address 198.51.100.1/24\n no shutdown\nexit\n')
OSPF = ('router ospf\n ospf router-id 192.0.2.1\n'
        ' network 192.0.2.0/30 area 0.0.0.0\n'
        ' network 198.51.100.0/24 area 0.0.0.0\n passive-interface eth2\nexit\n')
BGP = ('router bgp 64512\n bgp router-id 192.0.2.1\n no bgp ebgp-requires-policy\n'
       ' neighbor 192.0.2.2 remote-as 64513\n address-family ipv4 unicast\n'
       '  network 198.51.100.0/24\n  neighbor 192.0.2.2 activate\n exit-address-family\nexit\n')
BGP_POLICY = ('route-map ALLOW permit 10\nexit\n' + BGP.replace(' no bgp ebgp-requires-policy\n', '').replace(
    '  neighbor 192.0.2.2 activate\n',
    '  neighbor 192.0.2.2 activate\n  neighbor 192.0.2.2 route-map ALLOW in\n  neighbor 192.0.2.2 route-map ALLOW out\n'))
PROBES = (
    ('static_connected_peer', BASE + 'ip route 203.0.113.0/24 192.0.2.2\n', 'pass'),
    ('ospf_network_cidr', BASE + OSPF, 'pass'),
    ('ospf_interface_area', BASE + 'interface eth1\n ip ospf area 0.0.0.0\nexit\n'
     'interface eth2\n ip ospf area 0.0.0.0\nexit\n'
     'router ospf\n ospf router-id 192.0.2.1\n passive-interface eth2\nexit\n', 'pass'),
    ('ospf_area_option', BASE + OSPF.replace('exit\n', ' area 0.0.0.1 stub\nexit\n'), 'pass'),
    ('ospf_area_bare', BASE + 'router ospf\n area 0.0.0.0\nexit\n', 'fail'),
    ('ospf_wildcard_network', BASE + OSPF.replace('192.0.2.0/30', '192.0.2.0 0.0.0.3'), 'fail'),
    ('ospf_numbered_instance', BASE + OSPF.replace('router ospf\n', 'router ospf 1\n'), 'fail'),
    ('bgp_minimal', BASE + BGP, 'pass'),
    ('bgp_explicit_policy', BASE + BGP_POLICY, 'pass'),
    ('bgp_self_neighbor', BASE + BGP.replace('neighbor 192.0.2.2', 'neighbor 192.0.2.1'), 'fail'),
    ('bgp_invented_neighbor_keyword', BASE + BGP + 'router bgp 64512\n neighbor 192.0.2.2 ebgp-multipath\nexit\n', 'fail'),
)


def topology():
    return Topology.from_dict({'topology_id': 'grammar-probe', 'nodes': [
        {'name': 'Probe', 'kind': 'router', 'interfaces': [
            {'name': 'eth1', 'ipv4': '192.0.2.1/30'}, {'name': 'eth2', 'ipv4': '198.51.100.1/24'}]},
        {'name': 'Peer', 'kind': 'host', 'interfaces': [{'name': 'eth0', 'ipv4': '192.0.2.2/30'}]},
        {'name': 'Lan', 'kind': 'host', 'interfaces': [{'name': 'eth0', 'ipv4': '198.51.100.10/24'}]}],
        'links': [{'a': {'node': 'Probe', 'interface': 'eth1'}, 'b': {'node': 'Peer', 'interface': 'eth0'}},
                  {'a': {'node': 'Probe', 'interface': 'eth2'}, 'b': {'node': 'Lan', 'interface': 'eth0'}}]})


def inventory():
    result = subprocess.run(['docker', 'ps', '-a', '--format', '{{json .}}'],
                            text=True, capture_output=True, check=True, timeout=15)
    return {r['ID']: {k: r[k] for k in ('Names', 'State', 'Image')}
            for r in map(json.loads, result.stdout.splitlines())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with acquire(ROOT):
        args.out.mkdir(parents=True, exist_ok=False)
        evidence = Evidence(args.out)
        before = inventory()
        evidence.save('containers-before.json', before)
        lock = json.loads((ROOT / 'labs/triangle3/images.lock.json').read_text())
        rows = []
        for label, text, expected in PROBES:
            directory = args.out / label
            directory.mkdir()
            config = directory / 'Probe.conf'
            config.write_text(text)
            report = syntax_checker({'Probe': config}, topology(), lock, Evidence(directory / 'syntax')).to_dict()
            row = {'label': label, 'expected': expected, 'observed': report['status'],
                   'assertion_pass': report['status'] == expected,
                   'result': str(directory / 'syntax/syntax-result.json')}
            rows.append(row)
            print(label, report['status'], 'expected', expected, flush=True)
            if report['status'] == 'environment_error':
                break
        after = inventory()
        evidence.save('containers-after.json', after)
        passed = len(rows) == len(PROBES) and all(r['assertion_pass'] for r in rows) and before == after
        evidence.save('summary.json', {'at': datetime.now().astimezone().isoformat(),
            'scope': 'isolated grammar only; no protocol convergence or intent claim', 'entries': rows,
            'all_assertions_pass': passed, 'existing_containers_unchanged': before == after})
        return 0 if passed else 2


if __name__ == '__main__':
    sys.exit(main())
