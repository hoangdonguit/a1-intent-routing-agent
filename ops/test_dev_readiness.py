"""Readiness cannot accept missing evidence or a missing mandatory tool."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('readiness',Path(__file__).with_name('run_dev_readiness.py'))
readiness=importlib.util.module_from_spec(spec);spec.loader.exec_module(readiness)

class ReadinessChecks(unittest.TestCase):
    def test_reference_needs_all_real_evidenced_reports(self):
        with tempfile.TemporaryDirectory() as name:
            evidence=Path(name)/'command.json';evidence.write_text('{}')
            reports=[{'tool':t,'status':'pass','checks':[{'status':'pass','evidence':[str(evidence)]}]} for t in ['syntax_checker','protocol_scope','batfish_verifier','lab_ping_tester']]
            result={'status':'pass','reports':reports,'disagreements':[]}
            self.assertTrue(readiness.reference_assertion(result))
            result['reports']=reports[:-1];self.assertFalse(readiness.reference_assertion(result))
            result['reports']=reports;evidence.unlink();self.assertFalse(readiness.reference_assertion(result))
    def test_disagreement_never_qualifies_as_readiness(self):
        self.assertFalse(readiness.reference_assertion({'status':'pass','reports':[],'disagreements':[{'property_id':'x'}]}))

    def test_containerlab_runtime_is_not_frozen_but_templates_and_pins_are(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);lab=root/'labs/sixrouter';runtime=lab/'clab-a1-sixrouter';runtime.mkdir(parents=True)
            state=runtime/'.state.clab.yaml';state.write_text('old runtime')
            topology=lab/'sixrouter.clab.yml';topology.write_text('real template')
            pin=lab/'images.lock.json';pin.write_text('real pin')
            selected=readiness.source_files(root)
            self.assertNotIn(state,selected);self.assertIn(topology,selected);self.assertIn(pin,selected)
            plan={'source_sha256':{str(p):readiness.sha(p) for p in selected}}
            state.write_text('changed by deploy');readiness.validate(plan)
            pin.write_text('changed image pin')
            with self.assertRaisesRegex(RuntimeError,'source changed'):readiness.validate(plan)
