import unittest,json
from copy import deepcopy
from a1_intent_routing.bgp_ab_evidence_feedback import build
class ABEvidenceFeedbackTest(unittest.TestCase):
 def test_facts_without_diagnostic_config_or_parent_replacement(self):
  parent={'devices':[]};frame={'observations':{}}
  ab={'peer_prefix_rows':[{'finding':'same_prefix_sent_both_valid_peer_route_only_B','sender':'R1','receiver':'R2','prefix':'192.168.1.0/24','A':{'accepted':False,'local_paths':[{'local':True,'valid':False}]},'B':{'accepted':True,'peer_paths':[{'peer':{'peerId':'10.6.1.1'}}],'receiver_main_rib':[{'nexthops':[{'ip':'10.6.1.1','active':True}]}],'receiver_IN':['DIAG_AB_IMPORT_ONLY']}}],'H2_B_directions_validated':14,'H2_B_export_violations':0}
  before=deepcopy(ab);body=build({'status':'environment_error','reports':[]},parent,frame,ab)
  self.assertEqual(ab,before);self.assertNotIn('DIAG_AB_IMPORT_ONLY',json.dumps(body))
  self.assertEqual(body['causal_diagnostic']['observations'][0]['B_installed_next_hops'],['10.6.1.1'])
  self.assertIn('not diagnostic B',body['current_parent_warning'])
 def test_no_causal_fact_invented_for_unsent_prefix(self):
  body=build({'status':'fail','reports':[]},{'devices':[]},{'observations':{}},{'peer_prefix_rows':[{'finding':'sender_did_not_advertise_in_one_arm_IN_effect_not_identified'}],'H2_B_directions_validated':14,'H2_B_export_violations':0})
  self.assertEqual(body['causal_diagnostic']['observations'],[])
