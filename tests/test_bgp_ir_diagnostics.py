import json,unittest
from copy import deepcopy
from a1_intent_routing.bgp_ir_diagnostics import findings,report_with_findings
class DiagnosticTest(unittest.TestCase):
 def test_all_local_defects_no_decision_changes(self):
  ir={'version':'bgp-plan-v1','policies':[{'id':'p','rules':[{'id':'r','prefix':'none','action':'permit'},{'id':'r','prefix':'192.168.2.0/24','action':'deny'}],'default':'permit'}], 'devices':[{'id':'R1','asn':64500,'originate':['192.168.99.0/24'],'peers':[]}]}
  before=deepcopy(ir);errors=findings(json.dumps(ir),{'R1'})
  self.assertEqual(ir,before)
  self.assertEqual({e['path'] for e in errors},{'$.policies.0.rules.1.id','$.policies.0.rules.0.prefix'})
 def test_valid_but_wrong_network_is_not_auto_repaired(self):
  ir={'version':'bgp-plan-v1','policies':[], 'devices':[{'id':'R1','asn':64599,'originate':['192.168.99.0/24'],'peers':[]}]}
  self.assertEqual(findings(json.dumps(ir),{'R1'}),[])
 def test_incomplete_keeps_original_report(self):
  report={'errors':[{'observed':'Incomplete'}]}
  self.assertEqual(report_with_findings(report,'{',{'R1'}),report)
