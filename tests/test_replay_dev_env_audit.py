"""Replay orchestration contracts; no Docker, lab mutations or raw-run dependency."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('replay_audit',ROOT/'scripts/replay_dev_env_audit.py')
# The CLI imports its neighboring common evaluator.
import sys
sys.path.insert(0,str(ROOT/'scripts'))
replay=importlib.util.module_from_spec(spec);spec.loader.exec_module(replay)


def report(tool, checks=(), status='pass'):
    return {'tool':tool,'status':status,'checks':list(checks)}


class ReplayTests(unittest.TestCase):
    def test_gate_requires_diagnostic_and_never_deploys_candidate(self):
        item={'kind':'gate','diagnostic':'OSPF is not running in instance mode'}
        check={'property':'daemon_load','status':'fail','observed':item['diagnostic']}
        result={'status':'fail','gate':'syntax','reports':[report('syntax_checker',[check],'fail')]}
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)
            self.assertTrue(replay.assert_result(item,result,path)['assertion_pass'])
            (path/'lifecycle').mkdir()
            self.assertFalse(replay.assert_result(item,result,path)['assertion_pass'])
        check['observed']='Docker daemon unavailable'
        with tempfile.TemporaryDirectory() as name:
            self.assertFalse(replay.assert_result(item,result,Path(name))['assertion_pass'])

    def test_overall_fail_without_activation_evidence_is_insufficient(self):
        item={'kind':'activation'}
        result={'status':'fail','reports':[report(t) for t in ('syntax_checker','lab_ping_tester','batfish_verifier')]}
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)
            (path/'reset-isolation.json').write_text(json.dumps({'fresh_container_ids':True,'other_resources_unchanged':True}))
            self.assertFalse(replay.assert_result(item,result,path)['assertion_pass'])
            result['reports'][1]['checks']=[{'device':'R'+str(i),'property':'bgp_ipv4_activation','status':'fail','evidence':['command.json']} for i in range(1,7)]
            self.assertTrue(replay.assert_result(item,result,path)['assertion_pass'])
            result['status']='environment_error'
            self.assertFalse(replay.assert_result(item,result,path)['assertion_pass'])

    def test_fault_must_fail_the_target_in_both_semantic_tools(self):
        item={'kind':'fault','target':{'property':'ospf_interface:eth1','device':'R1'}}
        lab={'device':'R1','property':'ospf_interface.eth1','status':'fail'}
        bf={'device':'R1','property':'ospf_interface:eth1','status':'fail'}
        result={'status':'fail','reports':[report('syntax_checker'),report('lab_ping_tester',[lab],'fail'),report('batfish_verifier',[bf],'fail')]}
        self.assertTrue(replay.assert_result(item,result,Path('/unused'))['assertion_pass'])
        bf['device']='R2'
        self.assertFalse(replay.assert_result(item,result,Path('/unused'))['assertion_pass'])

    def test_reference_requires_all_three_tools(self):
        item={'kind':'reference'}
        result={'status':'pass','reports':[report('syntax_checker')]}
        self.assertFalse(replay.assert_result(item,result,Path('/unused'))['assertion_pass'])

    def test_code_fingerprint_excludes_generated_containerlab_metadata(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            (root/'labs/triangle3/frr').mkdir(parents=True)
            (root/'labs/triangle3/frr/daemons').write_text('ospfd=no\n')
            source=root/'labs/triangle3/triangle3.clab.yml';source.write_text('source topology')
            generated=root/'labs/triangle3/clab-a1-triangle3/topology-data.json'
            generated.parent.mkdir();generated.write_text('runtime before')
            with patch.object(replay,'ROOT',root):
                before=replay.code_hashes()
                generated.write_text('runtime after reset')
                self.assertEqual(before,replay.code_hashes())
                source.write_text('changed source topology')
                self.assertNotEqual(before,replay.code_hashes())

    def test_root_owned_lock_fallback_preserves_mutual_exclusion(self):
        from a1_intent_routing.run_lock import acquire
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'runs';path.mkdir();(path/'experiment.lock').touch()
            original=Path.open
            def open_existing(self,mode='r',*args,**kwargs):
                if self.name=='experiment.lock' and mode=='a+':raise PermissionError('root owned')
                return original(self,mode,*args,**kwargs)
            with patch.object(Path,'open',open_existing):
                with acquire(Path(name)):
                    with self.assertRaisesRegex(RuntimeError,'holds the project lab lock'):
                        acquire(Path(name))
