"""Offline baseline contracts, no inference/Docker calls."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from a1_intent_routing.one_pass import load_public_case,build_request,parse_configs,ModelOutputError
from a1_intent_routing.ollama_client import OllamaClient,LocalAPIError,metric_snapshot

ROOT=Path(__file__).resolve().parents[1]
SETTINGS=json.loads((ROOT/'configs/one-pass-pilot.json').read_text())


def response(content,reason='stop'):
    return {'done':True,'done_reason':reason,'message':{'content':content}}


class OnePassTests(unittest.TestCase):
    def test_public_loader_cannot_read_oracle_or_solution(self):
        original=Path.read_text;read=[]
        def watched(path,*a,**k):
            read.append(str(path))
            self.assertNotIn('/oracles/',str(path));self.assertNotIn('/solution/',str(path))
            return original(path,*a,**k)
        with patch.object(Path,'read_text',watched):
            case,topology,base=load_public_case(ROOT,'dev_path_regression_01')
            request=build_request(case,topology,base,SETTINGS)
        self.assertEqual(len(read),5)
        payload=json.loads(request['messages'][1]['content'])
        self.assertEqual(set(payload['base_configs']),{'R1','R2','R3'})
        self.assertNotIn('oracle',payload)
        self.assertNotIn('checks',payload)
        self.assertNotIn('regression_checks',payload)
        # Public path/regression intent and existing base routes must remain available.
        self.assertTrue(payload['constraints'])
        self.assertIn('ip route 192.168.2.0/24 10.0.23.1',payload['base_configs']['R3'])
        self.assertNotIn('VERIFIED',json.dumps(payload))
        with self.assertRaises(ValueError):load_public_case(ROOT,'eval_static_01')

    def test_strict_output_and_truncation_never_salvaged(self):
        configs={'R1':'hostname R1\n','R2':'hostname R2\n','R3':'hostname R3\n'}
        good=json.dumps({'configs':configs})
        self.assertEqual(parse_configs(response(good),configs),configs)
        for bad in (response(good,'length'),response('```json\n'+good+'\n```'),
                    response('{"configs":{},"configs":{}}'),response(json.dumps({'configs':configs|{'../../bad':'hostname X'}})),
                    response(json.dumps({'configs':configs|{'R1':'do shell touch /tmp/model-executed'}}))):
            with self.assertRaises(ModelOutputError):parse_configs(bad,configs)

    def test_actual_api_counts_and_nanoseconds_are_kept_distinct(self):
        metrics,missing=metric_snapshot({'prompt_eval_count':0,'eval_count':7,'total_duration':2000000000,'eval_duration':1500000000})
        self.assertEqual(metrics['input_tokens'],0)
        self.assertEqual(metrics['output_tokens'],7)
        self.assertEqual(metrics['api_total_seconds'],2)
        self.assertEqual(metrics['api_eval_seconds'],1.5)
        self.assertIsNone(metrics['api_load_seconds'])
        self.assertIn('api_load_seconds',missing)

    def test_client_has_one_generation_request_even_on_failure(self):
        client=OllamaClient()
        with patch.object(client,'request',side_effect=LocalAPIError('timeout')) as call:
            with self.assertRaises(LocalAPIError):client.chat_once({},1,'unused')
            self.assertEqual(call.call_count,1)
            self.assertEqual(call.call_args.args[0],'/api/chat')
        with self.assertRaises(ValueError):OllamaClient('http://0.0.0.0:11434')
        with self.assertRaises(ValueError):OllamaClient('https://example.com')

    def test_cli_status_keeps_failed_cases_and_restore_errors(self):
        spec=importlib.util.spec_from_file_location('pilot_exit_test',ROOT/'scripts/one_pass_pilot.py')
        pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
        self.assertEqual(pilot.sequence_exit_code([{'status':'pass'}],'restore-evidence'),0)
        self.assertEqual(pilot.sequence_exit_code([{'status':'fail'}],'restore-evidence'),1)
        self.assertEqual(pilot.sequence_exit_code([{'status':'pass'}],{'status':'environment_error'}),2)

    def test_parse_failure_does_not_evaluate_or_generate_again(self):
        spec=importlib.util.spec_from_file_location('pilot_test',ROOT/'scripts/one_pass_pilot.py')
        pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
        client=OllamaClient()
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(pilot,'check_model'), \
             patch.object(pilot,'clean_base',return_value='unit-reset-only'), \
             patch.object(pilot,'monitor_gpu'), \
             patch.object(pilot.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'','')), \
             patch.object(client,'request',return_value=({'models':[]},.01)), \
             patch.object(client,'chat_once',return_value=(response('broken-json'),.01)) as generation, \
             patch.object(pilot.evaluator,'run_case') as evaluate:
            record=pilot.run_trial('dev_static_01','unit',Path(directory)/'run',client)
            self.assertEqual(record['status'],'fail')
            self.assertEqual(record['repair_count'],0)
            self.assertEqual(record['generation_calls'],1)
            self.assertEqual(generation.call_count,1)
            evaluate.assert_not_called()
