"""Offline lab contracts and collision guards; no Docker/lab access from tests."""
import importlib.util
import json
from pathlib import Path
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('a1_lab', ROOT / 'scripts/lab.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class FakeSession:
    def __init__(self, containers):
        self.containers = containers

    def run(self, argv, **kwargs):
        if argv[:3] == ['docker', 'ps', '-a']:
            return types.SimpleNamespace(stdout='\n'.join(json.dumps({'Names': name, 'Labels': ''})
                                                         for name in self.containers))
        return types.SimpleNamespace(stdout=json.dumps([{'Config': {'Labels': self.containers[argv[2]]}}]))


class LabTests(unittest.TestCase):
    def test_manifest_preserves_graph_and_addresses_without_management_bypass(self):
        topology = lab.plan()
        manifest = json.loads(lab.TOPO.read_text())
        self.assertEqual(manifest['name'], lab.NAME)
        self.assertTrue(manifest['mgmt']['skip-when-unused'])
        self.assertFalse(manifest['mgmt']['external-access'])
        actual_edges = {frozenset(link['endpoints']) for link in manifest['topology']['links']}
        wanted_edges = {frozenset(f'{link[k]["node"]}:{link[k]["interface"]}' for k in ('a', 'b'))
                        for link in topology['links']}
        self.assertEqual(actual_edges, wanted_edges)
        self.assertEqual(set(manifest['topology']['nodes']), {n['name'] for n in topology['nodes']})
        for node in topology['nodes']:
            config = manifest['topology']['nodes'][node['name']]
            self.assertEqual(config['network-mode'], 'none')
            self.assertIn('@sha256:', config['image'])
            self.assertNotIn(':latest', config['image'])
            commands = config['exec']
            for iface in node['interfaces']:
                self.assertIn(f'ip address replace {iface["ipv4"]} dev {iface["name"]}', commands)
            if node['kind'] == 'host':
                self.assertIn(f'ip route replace default via {node["gateway"]} dev eth0', commands)
            for bind in config['binds']:
                self.assertNotIn('reference_configs', bind)
                self.assertNotIn('/solution/', bind)

    def test_other_projects_are_ignored_and_name_collisions_refused(self):
        self.assertEqual(lab.owned(FakeSession({'other-project': {}})), set())
        name = lab.cname('R1')
        with self.assertRaisesRegex(lab.LabError, 'colliding'):
            lab.owned(FakeSession({name: {'containerlab': lab.NAME}}))
        labels = {'containerlab': lab.NAME, 'a1.project': lab.PROJECT, 'a1.lab': 'triangle3'}
        with self.assertRaisesRegex(lab.LabError, 'colliding'):
            lab.owned(FakeSession({lab.cname('unexpected'): labels}))
        self.assertEqual(lab.owned(FakeSession({name: labels})), {name})
        with self.assertRaisesRegex(lab.LabError, 'owned containers'):
            lab.owned(FakeSession({name: labels}), must_exist=True)
