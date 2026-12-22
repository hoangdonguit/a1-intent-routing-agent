"""Operational gates against retained artifacts; no model or live lab calls."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import continue_dev_hybrid as supervisor


class SupervisorTest(unittest.TestCase):
    def setUp(self):
        path=supervisor.runner.OUT/'state.json'
        if not path.exists():
            self.skipTest('Local retained campaign artifacts unavailable')
        self.state=supervisor.runner.read(path)

    def test_both_ospf_outputs_and_three_static_stops(self):
        keys=['dev_ospf_01--B1--0','dev_ospf_01--A1--0']+[
            f'dev_static_02--A2--{i}' for i in range(3)]
        for key in keys:
            with self.subTest(key=key):
                self.assertTrue(supervisor.reviewed_stop(key,self.state['trajectories'][key]))

    def test_unknown_hash_or_task_rejected(self):
        key='dev_ospf_01--A1--0'
        t=deepcopy(self.state['trajectories'][key]);t['records'][-1]['candidate_hash']='unknown'
        self.assertFalse(supervisor.reviewed_stop(key,t))
        self.assertFalse(supervisor.reviewed_stop('dev_ospf_02--A1--0',self.state['trajectories'][key]))

    def test_other_warning_even_with_known_warning_is_rejected(self):
        key='dev_ospf_01--A1--0';t=self.state['trajectories'][key]
        result=deepcopy(supervisor.runner.read(Path(t['records'][-1]['directory'])/'result.json'))
        error=next(e for e in result['errors'] if e.get('property')=='parse_warnings')
        error['observed'].append({'Comment':'another parser failure'})
        with patch.object(supervisor.runner,'read',return_value=result):
            self.assertFalse(supervisor.reviewed_stop(key,t))

    def test_disagreement_is_not_ignored(self):
        key='dev_ospf_01--A1--0';t=self.state['trajectories'][key]
        result=deepcopy(supervisor.runner.read(Path(t['records'][-1]['directory'])/'result.json'))
        result['disagreements']=[{'property_id':'unexpected'}]
        with patch.object(supervisor.runner,'read',return_value=result):
            self.assertFalse(supervisor.reviewed_stop(key,t))

    def test_bgp_policy_names_do_not_change_reviewed_decisions(self):
        for method in ('B1','A1','A2'):
            key=f'dev_ebgp_prefix_02--{method}--0'
            if key not in self.state['trajectories']:
                self.skipTest('BGP02 artifacts unavailable')
            with self.subTest(method=method):
                self.assertTrue(supervisor.reviewed_stop(key,self.state['trajectories'][key]))

    def test_bgp_changed_decision_is_not_reviewed(self):
        key='dev_ebgp_prefix_02--A2--0'
        if key not in self.state['trajectories']:
            self.skipTest('BGP02 A2 unavailable')
        t=self.state['trajectories'][key]
        directory=Path(t['records'][-1]['directory'])
        original=supervisor.runner.read
        def changed(path):
            value=original(path)
            if Path(path)==directory/'ir.json':
                value['devices'][0]['asn']+=1
            return value
        with patch.object(supervisor.runner,'read',side_effect=changed):
            self.assertFalse(supervisor.reviewed_stop(key,t))

    def test_bgp_rendered_config_tampering_is_rejected(self):
        key='dev_ebgp_prefix_02--A2--0'
        if key not in self.state['trajectories']:
            self.skipTest('BGP02 A2 unavailable')
        with patch('a1_intent_routing.bgp_inline_compiler_v3.render',return_value={}):
            self.assertFalse(supervisor.reviewed_stop(key,self.state['trajectories'][key]))
