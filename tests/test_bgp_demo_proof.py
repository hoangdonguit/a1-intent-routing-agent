"""Saved-evidence demo must reject tampering and a non-failing initial record."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from demo_bgp_evidence import verified_proof

class BgpProofTests(unittest.TestCase):
    def test_changed_evidence_is_rejected_before_display(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);e=root/'evidence.json';e.write_text('{}');p=root/'proof.json'
            p.write_text(json.dumps({'proof_type':'linked-dev-bgp-model-repair-v1','evidence_sha256':{str(e):'wrong'}}))
            with self.assertRaisesRegex(ValueError,'hash mismatch'):verified_proof(p)

    def test_initial_pass_is_not_represented_as_repair_success(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a=root/'initial.json';a.write_text(json.dumps({'evaluation':{'status':'pass'}}));b=root/'full.json'
            b.write_text(json.dumps({'status':'pass','reports':[{'tool':t,'status':'pass'} for t in ['syntax_checker','protocol_scope','batfish_verifier','lab_ping_tester']]}))
            p=root/'proof.json';p.write_text(json.dumps({'proof_type':'linked-dev-bgp-model-repair-v1','initial_record':str(a),'full_evaluation':str(b),'evidence_sha256':{str(q):hashlib.sha256(q.read_bytes()).hexdigest() for q in [a,b]}}))
            with self.assertRaisesRegex(ValueError,'fail-to-full-pass'):verified_proof(p)
