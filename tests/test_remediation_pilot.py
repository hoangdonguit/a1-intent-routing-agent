"""Dev diagnostic scope and partial-evidence semantics, with no live tools."""
from copy import deepcopy
from pathlib import Path
import json
import io
from contextlib import redirect_stdout
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import dev_remediation_pilot as pilot


class DevPilotTests(unittest.TestCase):
    def test_diagnostic_deadline_reaches_client_without_changing_defaults(self):
        class Guard:
            def measure(self,p):return {'within_budget':True,'prompt_tokens':3}
        class Client:
            def chat_once(self,payload,timeout,path):
                self.timeout=timeout
                response={'done':True,'done_reason':'stop','message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})},
                          'prompt_eval_count':3,'eval_count':2,'total_duration':1000000000}
                path.write_text(json.dumps(response));return response,1
            def request(self,*args):return {'models':[{'name':'qwen','context_length':12288}]},0
        with tempfile.TemporaryDirectory() as directory:
            client=Client();payload={'model':'qwen','options':{'num_ctx':12288},'messages':[]}
            with patch.object(pilot,'check_candidate',return_value={'status':'fail','reports':[],'errors':[]}):
                _,record=pilot.generation({'case_id':'dev_static_01','routers':['R1']},payload,Path(directory)/'call',client,Guard(),timeout=900)
            self.assertEqual(client.timeout,900)
            self.assertEqual(record['generation_timeout_seconds'],900)
            self.assertEqual(pilot.SETTINGS['generation_timeout_seconds'],300)

    def test_all_eight_dev_pairs_change_only_system_and_never_read_answers(self):
        class Guard:
            def measure(self, payload):
                return {'within_budget': True, 'prompt_tokens': 1}
        read_text = Path.read_text
        paths = []
        def watched(path, *args, **kwargs):
            paths.append(str(path))
            self.assertNotIn('/reference/', str(path))
            self.assertNotIn('/oracle', str(path))
            self.assertNotIn('/evaluation/', str(path))
            return read_text(path, *args, **kwargs)
        with patch.object(Path, 'read_text', watched):
            branches = pilot.requests(Guard())
        self.assertEqual(len(branches), 16)
        self.assertEqual(len({r['case_id'] for r in branches}), 8)
        for old, new in zip(branches[::2], branches[1::2]):
            self.assertTrue(old['case_id'].startswith('dev_'))
            amended = deepcopy(new['payload'])
            amended['messages'][0] = old['payload']['messages'][0]
            self.assertEqual(old['payload'], amended)
            body = json.loads(old['payload']['messages'][1]['content'])
            self.assertNotIn('specification', body)
            self.assertNotIn('oracle', body)
        self.assertTrue(paths)

    def test_syntax_and_batfish_pass_are_not_full_intent_pass(self):
        def good(tool):
            return {'tool': tool, 'status': 'pass', 'checks': [{'status': 'pass', 'evidence': ['real.json']}], 'errors': []}
        result = pilot.partial_result([good('syntax_checker'), good('protocol_scope'), good('batfish_verifier')])
        self.assertEqual(result['status'], 'environment_error')
        self.assertEqual(result['missing_tools'], ['lab_ping_tester'])
        self.assertEqual(result['gate'], 'lab_not_run')

    def test_tool_environment_errors_never_reach_model_as_candidate_fail(self):
        reports = [{'tool': 'syntax_checker', 'status': 'environment_error', 'errors': []}]
        self.assertEqual(pilot.partial_result(reports)['gate'], 'tool_environment')
        self.assertEqual(pilot.partial_result(reports)['status'], 'environment_error')

    def test_v4_changes_only_bgp_grammar_and_default_is_still_v1(self):
        from a1_intent_routing.benchmark import select_prompt
        old, _, _ = select_prompt(ROOT, 'frr-system-v3-positive-grammar')
        new, _, _ = select_prompt(ROOT, 'frr-system-v4-explicit-policy')
        self.assertEqual(old.split('eBGP:')[0], new.split('eBGP:')[0])
        self.assertIn('no bgp ebgp-requires-policy', old)
        self.assertNotIn('no bgp ebgp-requires-policy', new)
        self.assertIn('route-map <import-policy> in', new)
        self.assertIn('route-map <export-policy> out', new)
        _, selected, _ = select_prompt(ROOT)
        self.assertEqual(selected['version'], 'frr-system-v1')

    def test_observed_failure_retains_real_errors(self):
        error = {'status': 'fail', 'device': 'R1', 'property': 'vtysh_parser', 'observed': 'rejected', 'evidence': ['real.json']}
        result = pilot.partial_result([{'tool': 'syntax_checker', 'status': 'fail', 'errors': [error]}])
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(result['errors'][0]['device'], 'R1')
        self.assertEqual(result['errors'][0]['tool'], 'syntax_checker')


class FaultReadinessTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((ROOT / 'tests/fixtures/remediation-static-fault.json').read_text())
        self.result = self.fixture['result']
        self.target = self.fixture['target']

    def test_saved_real_fault_matches_canonical_id_in_both_tools(self):
        assertion = pilot.fault_assertion(self.result, self.target)
        self.assertTrue(assertion['assertion_pass'])
        self.assertTrue(all(assertion['targeted_failures'].values()))

    def test_wrong_flow_device_status_or_missing_evidence_is_not_detection(self):
        for change in ('flow', 'device', 'status', 'evidence', 'environment', 'missing_tool'):
            result = deepcopy(self.result)
            lab = next(r for r in result['reports'] if r['tool'] == 'lab_ping_tester')
            check = lab['checks'][0]
            if change == 'flow':
                check['property_id'] = 'traffic:1:reachability'
            elif change == 'device':
                check['device'] = 'H9'
            elif change == 'status':
                check['status'] = 'pass'
            elif change == 'evidence':
                check['evidence'] = []
            elif change == 'environment':
                result['status'] = 'environment_error'
            else:
                result['reports'].remove(lab)
            target = dict(self.target, device='H1')
            self.assertFalse(pilot.fault_assertion(result, target)['assertion_pass'], change)

    def test_ospf_property_alias_and_prefix_device_constraint(self):
        for wanted, native in [('ospf_interface:eth1', 'ospf_interface.eth1'),
                               ('prefix:192.0.2.0/24', 'prefix:192.0.2.0/24')]:
            result = deepcopy(self.result)
            for report in result['reports']:
                if report['tool'] in ('lab_ping_tester', 'batfish_verifier'):
                    check = report['checks'][0]
                    check.update(device='R1', property=native if report['tool'] == 'lab_ping_tester' else wanted)
                    check.pop('property_id', None)
            target = {'property': wanted, 'device': 'R1'}
            self.assertTrue(pilot.fault_assertion(result, target)['assertion_pass'])
            self.assertFalse(pilot.fault_assertion(result, dict(target, device='R2'))['assertion_pass'])

    def test_replay_continues_past_detected_static_fault_and_restores(self):
        # Mocked orchestration only: no root, Docker, model, or live lab calls.
        import benchmark_faults
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, output = root / 'source', root / 'output'
            source.mkdir()
            output.mkdir()
            (source / 'summary.json').write_text(json.dumps({'diagnostic_status': 'completed', 'records': []}))
            original_read = pilot.read
            entries = [{'split': 'dev', 'case_id': f'dev_static_0{i}', 'path': str(root / f'case{i}')}
                       for i in (1, 2)]
            def read(path):
                if Path(path) == ROOT / 'data/benchmark/manifest.json':
                    return {'entries': entries}
                if Path(path).name == 'public.json':
                    return {}
                return original_read(path)
            def evaluate(case, split, configs, out):
                Path(out).mkdir(parents=True)
                return {'status': 'pass'} if Path(configs).name == 'reference' else deepcopy(self.result)
            with patch.object(pilot, 'read', side_effect=read), \
                 patch.object(pilot.v.lab, 'require_root'), \
                 patch.object(pilot, 'require_batfish'), \
                 patch.object(pilot, 'evaluate', side_effect=evaluate) as evaluator, \
                 patch.object(benchmark_faults, 'mutate', return_value=self.target), \
                 patch.object(pilot.Evidence, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')), \
                 redirect_stdout(io.StringIO()):
                status = pilot.verify_saved(source, output)
            self.assertEqual(status, 0)
            self.assertEqual(evaluator.call_count, 4)
            summary = original_read(output / 'summary.json')
            self.assertIsNone(summary['first_error'])
            self.assertEqual(len(summary['restore']), 2)
            self.assertTrue(original_read(output / 'faults/summary.json')['all_assertions_pass'])


if __name__ == '__main__':
    unittest.main()
