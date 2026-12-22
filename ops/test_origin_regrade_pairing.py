import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('pairing',Path(__file__).with_name('finalize_origin_regrade.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PairingTest(unittest.TestCase):
    def test_does_not_lose_prefix_disagreement_when_offline_report_lacks_id(self):
        bf={'tool':'batfish_verifier','status':'fail','checks':[{'device':'R2','property':'prefix:192.0.2.0/24','status':'fail','evidence':['bf']}]}
        lab={'tool':'lab_ping_tester','status':'pass','checks':[{'device':'R2','property':'prefix:192.0.2.0/24','property_id':'R2:prefix:192.0.2.0/24','status':'pass','evidence':['lab']}]}
        result=m.pair_reports([bf],lab)
        self.assertEqual(['R2:prefix:192.0.2.0/24'],[x['property_id'] for x in result['disagreements']]);self.assertNotIn('property_id',bf['checks'][0])

if __name__=='__main__':unittest.main()
