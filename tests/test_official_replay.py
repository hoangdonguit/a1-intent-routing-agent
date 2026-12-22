"""Assertions for preserved coverage and targeted controls in the small saved replay."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import replay_official_evaluator as replay


class OfficialReplayTests(unittest.TestCase):
    def result(self, status, bf_status, checks):
        return {'status':status,'reports':[{'tool':'syntax_checker','status':'pass'}, {'tool':'lab_ping_tester','status':'fail','checks':checks}, {'tool':'batfish_verifier','status':bf_status,'checks':checks}]}

    def test_known_parser_coverage_can_be_confirmed_but_transport_cannot(self):
        item={'kind':'candidate','expected_status':'environment_error','expected_batfish_status':'environment_error','expected_lab_status':'fail'}
        warning={'property':'parse_warnings','status':'environment_error'}
        self.assertTrue(replay.assertion(item,self.result('environment_error','environment_error',[warning]))['assertion_pass'])
        outage={'property':'batfish_environment','status':'environment_error'}
        self.assertFalse(replay.assertion(item,self.result('environment_error','environment_error',[warning,outage]))['assertion_pass'])

    def test_fault_requires_matching_property_and_device_in_both_tools(self):
        item={'kind':'fault','expected_status':'fail','target':{'device':'R2','property':'prefix:192.168.1.0/24'}}
        fail={'device':'R2','property':'prefix:192.168.1.0/24','property_id':'R2:prefix:192.168.1.0/24','status':'fail'}
        self.assertTrue(replay.assertion(item,self.result('fail','fail',[fail]))['assertion_pass'])
        fail['device']='R1'
        self.assertFalse(replay.assertion(item,self.result('fail','fail',[fail]))['assertion_pass'])
