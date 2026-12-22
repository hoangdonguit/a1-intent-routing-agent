"""Saved-output regressions: preserve config and FRR facts; retain disagreement."""
import json
from pathlib import Path
import tempfile
import unittest
from a1_intent_routing.batfish import snapshot
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.evaluation import combine
from a1_intent_routing.verifiers import parse_bgp_summary,prefix_check_ready
ROOT=Path(__file__).resolve().parents[1]


class SavedOutputTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'tests/fixtures/evaluator-errors-20261112.json').read_text())

    def test_wrapper_preserves_lines_rejected_by_pinned_batfish(self):
        for case in self.data['wrapper_cases']:
            with self.subTest(case=case['case_id']),tempfile.TemporaryDirectory() as d:
                root=Path(d);source=root/'configs';source.mkdir()
                for n,text in case['configs'].items():(source/(n+'.conf')).write_text(text)
                _,_,topology,_=load_public(ROOT,case['case_id'],'evaluation')
                snap=snapshot(topology,{n:source/(n+'.conf') for n in case['configs']},root/'snapshot')
                actual={p.name:p.read_text() for p in (snap/'configs').glob('*.conf')}
                self.assertEqual(actual,case['snapshot_configs'])
                for warning in case['warnings']:
                    self.assertEqual(actual[Path(warning['Filename']).name].splitlines()[warning['Line']-1].strip(),warning['Text'].strip())

    def test_bgp_parser_keeps_policy_and_peer_states_from_raw_output(self):
        raw=self.data['bgp_summary_R1'];parsed=parse_bgp_summary(raw)
        self.assertEqual(parsed,raw)
        self.assertTrue(any(x['state']=='Established' and x['peerState']=='Policy' for x in parsed['peers'].values()))
        self.assertTrue(any(x['state']=='Active' for x in parsed['peers'].values()))

    def test_missing_raw_prefix_remains_missing_and_disagreement_remains_env(self):
        pair=self.data['prefix_pair'];lab=next(c for c in pair['observations'] if c['tool']=='lab_ping_tester');bf=next(c for c in pair['observations'] if c['tool']=='batfish_verifier')
        rib=json.loads(self.data['frr_rib_stdout']);req=lab['expected']
        self.assertEqual(rib.get(req['prefix'],[]),lab['observed'])
        self.assertFalse(prefix_check_ready({req['node']:rib},req))
        self.assertEqual(bf['expected'],req);self.assertTrue(bf['observed'])
        reports=[{'tool':'syntax_checker','status':'pass','checks':[]}, {'tool':'lab_ping_tester','status':'fail','checks':[lab]}, {'tool':'batfish_verifier','status':'pass','checks':[bf]}]
        result=combine(reports);self.assertEqual(result['status'],'environment_error');self.assertEqual(len(result['disagreements']),1)
