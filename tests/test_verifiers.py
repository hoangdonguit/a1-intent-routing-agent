"""Pure parser/status tests; these never access Docker or claim integration coverage."""
from pathlib import Path
import json
import subprocess
import tempfile
import types
import unittest

from a1_intent_routing.verifiers import (EnvironmentFailure, Evidence, Finding, Report,
    diagnostic_failed, ecmp_present, parse_ping, parse_traceroute, selected_fib, parse_ospf_neighbors, routing_check_ready)


class ParserTests(unittest.TestCase):
    def test_path_mapping_keeps_loops_and_rejects_partial_trace(self):
        mapping={'192.168.1.1':'R1','10.0.12.2':'R2','192.168.2.10':'H2'}
        text='traceroute to 192.168.2.10\n 1 192.168.1.1 0.1 ms\n 2 10.0.12.2 0.2 ms\n 3 192.168.2.10 0.3 ms\n'
        self.assertEqual(parse_traceroute(text,mapping,'H1','192.168.2.10'),['H1','R1','R2','H2'])
        for bad in (text.replace('10.0.12.2','*'),text.replace('10.0.12.2','203.0.113.2'),text.rsplit(' 3',1)[0]):
            with self.assertRaises(EnvironmentFailure):
                parse_traceroute(bad,mapping,'H1','192.168.2.10')
        loop=text.replace(' 2 10.0.12.2',' 2 192.168.1.1')
        self.assertEqual(parse_traceroute(loop,mapping,'H1','192.168.2.10'),['H1','R1','R1','H2'])

    def test_pinned_ospf_json_from_real_recording(self):
        path=Path(__file__).parent/'fixtures/frr-10.7.1/ospf-neighbors.json'
        entries=parse_ospf_neighbors(json.loads(path.read_text()))
        self.assertEqual(len(entries),2)
        self.assertTrue(all(n['nbrState'].startswith('Full') for n in entries))
        with self.assertRaises(EnvironmentFailure):
            parse_ospf_neighbors({'neighbors': []})

    def test_ospf_full_alone_does_not_establish_rib_convergence(self):
        check=types.SimpleNamespace(node='R1',prefix='192.0.2.0/24',protocol='ospf',next_hop='10.0.0.2')
        self.assertFalse(routing_check_ready({'R1':{}},check))
        route={'protocol':'ospf','selected':True,'nexthops':[{'ip':'10.0.0.2','active':True}]}
        self.assertTrue(routing_check_ready({'R1':{'192.0.2.0/24':[route]}},check))
        route['nexthops'][0]['active']=False
        self.assertFalse(routing_check_ready({'R1':{'192.0.2.0/24':[route]}},check))

    def test_ping_no_response_is_failure_but_missing_tool_is_environment(self):
        good=subprocess.CompletedProcess([],0,'2 packets transmitted, 2 packets received, 0% packet loss','')
        bad=subprocess.CompletedProcess([],1,'2 packets transmitted, 0 packets received, 100% packet loss','')
        self.assertTrue(parse_ping(good)['reachable'])
        self.assertFalse(parse_ping(bad)['reachable'])
        with self.assertRaises(EnvironmentFailure):
            parse_ping(subprocess.CompletedProcess([],127,'','ping not found'))

    def test_ecmp_detection_uses_longest_prefix_and_never_claims_exhaustive_probes(self):
        routes=[{'dst':'default','nexthops':[{},{}]}, {'dst':'192.0.2.0/24','dev':'eth1'}]
        self.assertFalse(ecmp_present({'R':routes},'192.0.2.2'))
        self.assertTrue(ecmp_present({'R':routes},'198.51.100.2'))
        self.assertEqual(selected_fib(routes,'192.0.2.2')['dev'],'eth1')
        self.assertIsNone(selected_fib([],'192.0.2.2'))

    def test_frr_exit_zero_with_diagnostic_is_not_pass(self):
        self.assertTrue(diagnostic_failed(subprocess.CompletedProcess([],0,'','% Unknown command: broken\n')))
        self.assertTrue(diagnostic_failed(subprocess.CompletedProcess([],1,'','')))
        self.assertFalse(diagnostic_failed(subprocess.CompletedProcess([],0,'','')))
        self.assertFalse(diagnostic_failed(subprocess.CompletedProcess([],0,'% Configuration applied with notes:\nNo changes found to be committed!\n','')))
        self.assertTrue(diagnostic_failed(subprocess.CompletedProcess([],0,'% Configuration applied with notes:\nSome unknown warning\n','')))
        self.assertTrue(diagnostic_failed(subprocess.CompletedProcess([],0,'line 5: % Unknown command: broken','')))

    def test_empty_bgp_requires_loaded_inactive_ipv4_evidence(self):
        from a1_intent_routing.verifiers import resolve_empty_bgp_summary
        running = ('router bgp 65001\n no bgp default ipv4-unicast\n'
                   ' neighbor 10.0.0.2 remote-as 65002\n'
                   ' address-family ipv4 unicast\n  network 192.0.2.0/24\n'
                   ' exit-address-family\nexit\n')
        result = resolve_empty_bgp_summary({}, running, 'zebra bgpd', {})
        self.assertEqual(result['peers'], {})
        self.assertEqual(result['as'], 65001)
        for config, daemons, all_af in [
            (running, 'zebra', {}),
            (running.replace('  network', '  neighbor 10.0.0.2 activate\n  network'), 'bgpd', {}),
            (running.replace(' no bgp default ipv4-unicast\n', ''), 'bgpd', {}),
            (running.replace('router bgp 65001', 'router bgp 65001 vrf blue'), 'bgpd', {}),
            (running, 'bgpd', {'ipv6Unicast': {}}),
            ('', 'bgpd', {}),
        ]:
            with self.assertRaises(EnvironmentFailure):
                resolve_empty_bgp_summary({}, config, daemons, all_af)

    def test_status_preserves_environment_error_and_unsupported(self):
        with self.assertRaises(ValueError):
            Finding(None,'status',None,None,[],status='unknown')
        report=Report('lab')
        self.assertEqual(report.status,'environment_error')
        report.checks=[Finding('R1','path',['R1','R2'],['R1','R3'],['trace.json'],'fail')]
        self.assertEqual(report.status,'fail')
        report.checks.append(Finding(None,'reset','clean','timeout',['reset.json'],'environment_error'))
        self.assertEqual(report.status,'environment_error')
        report.checks=[Finding('R1','path',True,True,['trace.json'])]
        report.unsupported=['ECMP all_paths not exhaustively observed']
        self.assertEqual(report.status,'environment_error')
        report.unsupported=[]
        report.checks=[Finding('R1','path',True,True,[])]
        self.assertEqual(report.status,'environment_error')

    def test_command_timeout_is_logged_and_never_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence=Evidence(directory)
            with self.assertRaises(EnvironmentFailure):
                evidence.run(['python3','-c','import time; time.sleep(2)'],timeout=.02)
            self.assertTrue(Path(evidence.last).is_file())
            self.assertIn('error',Path(evidence.last).read_text())

class InterfaceStateTests(unittest.TestCase):
    def test_actual_iproute_json_and_secondary_addresses_are_preserved(self):
        from a1_intent_routing.verifiers import parse_interface_state
        # Recorded fixture below is versioned separately from ignored runtime evidence.
        source=Path(__file__).parent/'fixtures/frr-10.7.1/interface-addresses.json'
        state=parse_interface_state(json.loads(source.read_text()))
        self.assertEqual(state['eth1'],{'prefixes':['10.0.12.1/30'],'up':True})
        raw=json.loads(source.read_text());raw[1]['addr_info'].append({'family':'inet','local':'10.99.0.1','prefixlen':24})
        self.assertEqual(len(parse_interface_state(raw)['eth1']['prefixes']),2)
        raw[1]['flags'].remove('UP');self.assertFalse(parse_interface_state(raw)['eth1']['up'])
        with self.assertRaises(EnvironmentFailure):parse_interface_state({'unsupported':'shape'})

class BGPAndConvergenceTests(unittest.TestCase):
    def test_actual_frr107_bare_summary_and_wrapper_normalize_identically(self):
        from a1_intent_routing.verifiers import parse_bgp_summary
        raw=json.loads((Path(__file__).parent/'fixtures/frr-10.7.1/bgp-summary.json').read_text())
        self.assertEqual(parse_bgp_summary(raw),parse_bgp_summary({'ipv4Unicast':raw}))
        self.assertEqual(raw['as'],65001)
        self.assertTrue(all(p['state']=='Established' for p in raw['peers'].values()))
        with self.assertRaises(EnvironmentFailure):parse_bgp_summary({'unexpected':{}})
    def test_established_peers_do_not_prove_all_required_prefixes_are_installed(self):
        from a1_intent_routing.verifiers import prefix_check_ready
        ribs=json.loads((Path(__file__).parent/'fixtures/frr-10.7.1/bgp-routes.json').read_text())
        check={'node':'R1','prefix':'192.168.2.0/24','protocol':'bgp','present':True}
        self.assertTrue(prefix_check_ready({'R1':ribs},check))
        self.assertFalse(prefix_check_ready({'R1':{}},check))
        check['protocol']='ospf';self.assertFalse(prefix_check_ready({'R1':ribs},check))
