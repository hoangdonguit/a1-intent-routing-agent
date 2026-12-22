"""Offline diagnostics/isolation contracts, not live FRR or routing evidence."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from a1_intent_routing.agent import trajectory
from a1_intent_routing.context import bounded_feedback
from a1_intent_routing.contracts import Interface, Node
from a1_intent_routing.frr_diagnostics import observation
from a1_intent_routing.isolation import isolation_changes
from a1_intent_routing.one_pass import ModelOutputError, parse_configs


class OutputLocationTests(unittest.TestCase):
    def test_valid_area_keyword_is_allowed_but_not_certified_by_policy(self):
        config = 'hostname R1\nrouter ospf\n area 0.0.0.1 stub\nexit\n'
        response = {'done': True, 'done_reason': 'stop', 'message': {'content': json.dumps({'configs': {'R1': config}})}}
        self.assertEqual(parse_configs(response, ['R1']), {'R1': config})
        # The incomplete form must reach the real parser rather than be silently
        # fixed or treated as syntax-verified by this word-level execution gate.
        response['message']['content'] = json.dumps({'configs': {'R1': 'router ospf\n area 0.0.0.0\n'}})
        self.assertIn('area 0.0.0.0', parse_configs(response, ['R1'])['R1'])

    def test_policy_finding_points_to_router_line_and_preserves_statement(self):
        response = {'done': True, 'done_reason': 'stop', 'message': {'content': json.dumps(
            {'configs': {'R1': 'hostname R1\nrouter ospf\n area 0.0.0.0\n'}})}}
        # Use a definitely prohibited keyword; this contract is independent of
        # whether a valid FRR keyword is added after a grammar probe.
        response['message']['content'] = response['message']['content'].replace('area 0.0.0.0', 'do show version')
        with self.assertRaises(ModelOutputError) as raised:
            parse_configs(response, ['R1'])
        finding = raised.exception.finding('raw.json')
        self.assertEqual(finding['device'], 'R1')
        self.assertEqual(finding['observed']['category'], 'execution_policy')
        self.assertEqual(finding['observed']['line'], 3)
        self.assertEqual(finding['observed']['statement'], 'do show version')
        self.assertEqual(finding['evidence'], ['raw.json'])

    def test_truncation_is_contract_failure_and_cannot_be_evaluated(self):
        class Client:
            def chat_once(self, payload, timeout, path):
                response = {'done': True, 'done_reason': 'length', 'message': {'content': '{}'}}
                path.write_text(json.dumps(response))
                return response, .01
        with tempfile.TemporaryDirectory() as root:
            def forbidden(*args):
                self.fail('Incomplete generation must never be deployed')
            summary = trajectory('B1', {'messages': []}, ['R1'], Client(), forbidden, Path(root) / 'run')
            record = json.loads(Path(summary['rounds'][0]).read_text())
        error = record['evaluation']['errors'][0]
        self.assertEqual(error['observed']['category'], 'output_contract')
        self.assertEqual(summary['status'], 'fail')
        self.assertIsNone(summary['cumulative']['input_tokens'])


class IsolationTests(unittest.TestCase):
    def inventory(self):
        return {'other': {'a': {'Names': 'outside', 'State': 'running', 'Image': 'fixed'}},
                'own': ['old'], 'networks': ['n1', 'n2'],
                'routes': [{'dst': 'default', 'dev': 'wifi', 'metric': 600, 'flags': []},
                           {'dst': '192.0.2.0/24', 'dev': 'eth0'}]}

    def test_route_order_and_new_owned_ids_do_not_mean_host_mutation(self):
        before = self.inventory()
        after = deepcopy(before)
        after['routes'].reverse()
        after['networks'].reverse()
        after['own'] = ['fresh']
        self.assertTrue(isolation_changes(before, after)['other_resources_unchanged'])

    def test_metric_linkdown_and_duplicate_routes_remain_blocking(self):
        before = self.inventory()
        for change in ('metric', 'flags', 'duplicate'):
            after = deepcopy(before)
            if change == 'metric':
                after['routes'][0]['metric'] = 20600
            elif change == 'flags':
                after['routes'][0]['flags'] = ['linkdown']
            else:
                after['routes'].append(deepcopy(after['routes'][0]))
            result = isolation_changes(before, after)
            self.assertFalse(result['other_resources_unchanged'])
            self.assertTrue(result['outside_changes']['host_routes']['added'])

    def test_outside_container_and_network_changes_remain_blocking(self):
        before = self.inventory()
        for part in ('other', 'networks'):
            after = deepcopy(before)
            if part == 'other':
                after['other']['a']['State'] = 'exited'
            else:
                after['networks'].append('new')
            self.assertFalse(isolation_changes(before, after)['other_resources_unchanged'])


class FRRDiagnosticTests(unittest.TestCase):
    def router(self):
        return Node('R1', 'router', (Interface('eth1', '192.0.2.1/30'),))

    def test_unknown_command_keeps_line_and_raw_transcript(self):
        result = subprocess.CompletedProcess([], 2, '', 'line 17: % Unknown command[28]:  neighbor 192.0.2.2 invented\n')
        actual = observation(result, 'hostname R1\n', self.router())
        self.assertEqual(actual['diagnostics']['rejected_statements'],
                         [{'line': 17, 'statement': 'neighbor 192.0.2.2 invented'}])
        self.assertEqual(actual['stderr'], result.stderr)

    def test_self_neighbor_is_annotated_only_when_frr_reports_it(self):
        config = 'neighbor 192.0.2.1 remote-as 64513\nneighbor 192.0.2.2 remote-as 64513\n'
        result = subprocess.CompletedProcess([], 13, '% Can not configure the local system as neighbor\n',
            'line 6: Failure to communicate[13] to bgpd, line:  neighbor 192.0.2.1 remote-as 64513\n')
        actual = observation(result, config, self.router())
        self.assertEqual(len(actual['diagnostics']['neighbor_address_is_local']), 1)
        self.assertEqual(actual['diagnostics']['neighbor_address_is_local'][0]['local_interface'], 'eth1')
        result.stdout = ''
        self.assertNotIn('neighbor_address_is_local', observation(result, config, self.router()).get('diagnostics', {}))

    def test_salient_statement_survives_feedback_bounding(self):
        result = subprocess.CompletedProcess([], 2, 'verbose transcript ' * 500,
            'line 17: % Unknown command[28]:  neighbor 192.0.2.2 invented\n')
        actual = observation(result, '', self.router())
        evaluation = {'errors': [{'status': 'fail', 'device': 'R1', 'property': 'vtysh_parser',
                                 'observed': actual, 'evidence': ['raw.json']}]}
        feedback = bounded_feedback(evaluation)
        self.assertIn('neighbor 192.0.2.2 invented', feedback[0]['observed']['summary'])
        self.assertTrue(feedback[0]['observed']['truncated'])


if __name__ == '__main__':
    unittest.main()
