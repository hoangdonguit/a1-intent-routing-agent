import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_unified_context import matches_latest
class ActualContextTest(unittest.TestCase):
    def test_latest_invalid_raw_is_still_aligned(self):
        raw='{incomplete';p={'messages':[{'role':'assistant','content':raw},{'role':'user','content':'FAIL'}]}
        self.assertTrue(matches_latest(p,{'message':{'content':raw}}))
    def test_old_valid_output_does_not_match_new_error_output(self):
        p={'messages':[{'role':'assistant','content':'old valid IR'},{'role':'user','content':'new invalid prefix'}]}
        self.assertFalse(matches_latest(p,{'message':{'content':'latest invalid IR'}}))
if __name__=='__main__':unittest.main()
