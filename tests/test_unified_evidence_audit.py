import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from audit_unified_run import audit,digest

class AuditTest(unittest.TestCase):
    def make(self,d,status='fail'):
        p=d/'round';p.mkdir();payload={'messages':[{'role':'user','content':'public'}],'options':{'seed':539}}
        result={'status':status,'reports':[],'errors':[]}
        for name,value in [('payload.json',payload),('raw-response.json',{'done_reason':'stop'}),('result.json',result)]:
            (p/name).write_text(json.dumps(value))
        row={'round':0,'directory':str(p),'messages_hash':digest(payload['messages']),'options_hash':digest(payload['options']),
             'status':status,'materialization_valid':False}
        state={'trajectories':{'case--B1--0':{'records':[row]}},'restore':{'status':'pass'}}
        (d/'state.json').write_text(json.dumps(state));return p
    def test_consistent_failed_record_passes_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.make(d);self.assertTrue(audit(d)['integrity_pass'])
    def test_payload_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=self.make(d);v=json.loads((p/'payload.json').read_text());v['options']['seed']=42;(p/'payload.json').write_text(json.dumps(v))
            self.assertTrue(any('hash mismatch' in i['error'] for i in audit(d)['issues']))
    def test_pass_without_mandatory_reports_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.make(d,'pass');self.assertFalse(audit(d)['integrity_pass'])

if __name__=='__main__':unittest.main()
