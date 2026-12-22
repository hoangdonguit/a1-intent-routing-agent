"""Resume guards for bounded dev continuation; no live model or Docker."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('remaining',Path(__file__).with_name('finish_bgp_dev_repairs.py'))
remaining=importlib.util.module_from_spec(spec);spec.loader.exec_module(remaining)

class RemainingGuards(unittest.TestCase):
    def test_partial_round_is_preserved_not_reissued(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);(directory/remaining.CID).mkdir();(directory/remaining.CID/'raw-response.json').write_text('partial')
            with self.assertRaisesRegex(RuntimeError,'Incomplete round retained'):
                remaining.completed_record(directory,3)

    def test_source_drift_blocks_resume(self):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/'source.py';p.write_text('old')
            plan={'source_sha256':{str(p):remaining.sha(p)}}
            remaining.validate_freeze(plan);p.write_text('new')
            with self.assertRaisesRegex(RuntimeError,'Frozen source/input changed'):
                remaining.validate_freeze(plan)

    def test_offline_ready_needs_all_three_tools(self):
        r={'evaluation':{'status':'environment_error','gate':'lab_not_run','reports':[{'tool':t,'status':'pass'} for t in ['syntax_checker','protocol_scope','batfish_verifier']]}}
        self.assertEqual(remaining.stop_reason(r),'awaiting_lab')
        r['evaluation']['reports'][-1]['status']='fail'
        self.assertEqual(remaining.stop_reason(r),'environment_blocked')
        r['evaluation']['status']='fail';r['evaluation']['gate']='observed_candidate_failure'
        self.assertIsNone(remaining.stop_reason(r))

    def test_resume_of_completed_offline_ready_round_does_not_generate_again(self):
        import hashlib,json,sys
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);round_dir=root/'round-3'/remaining.CID;round_dir.mkdir(parents=True)
            (round_dir/'candidate').mkdir();config=round_dir/'candidate/R1.conf';config.write_text('hostname R1\n')
            request=round_dir/'request.json';request.write_text('{}')
            remaining.save(round_dir/'raw-response.json',{'message':{'content':json.dumps({'configs':{'R1':'hostname R1\n'}})}})
            remaining.save(round_dir/'record.json',{'repair_index':3,'request_sha256':remaining.sha(request),'candidate_sha256':{'R1.conf':remaining.sha(config)},'metrics':{},'evaluation':{'status':'environment_error','gate':'lab_not_run','reports':[{'tool':t,'status':'pass'} for t in ['syntax_checker','protocol_scope','batfish_verifier']]}})
            remaining.save(root/'round-3/summary.json',{'first_error':None,'completed_responses':1})
            remaining.save(root/'plan.json',{'repair_indices':[3,4,5],'source_sha256':{str(request):remaining.sha(request)},'scope':'test only'})
            with patch.object(sys,'argv',['control','--resume','--out',str(root)]),patch.object(remaining.subprocess,'run') as invoke,patch.object(remaining.subprocess,'Popen') as launch:
                self.assertEqual(remaining.main(),0)
                invoke.assert_not_called();launch.assert_not_called()
            self.assertEqual(remaining.read(root/'summary.json')['state'],'awaiting_lab')
            self.assertFalse((root/'round-4').exists())
