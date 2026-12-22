from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from a1_intent_routing import bgp_patch_acceptance as a
from a1_intent_routing.bgp_plan import PlanError

class AdmissionTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.evidence=Path(self.tmp.name)/'proof';self.evidence.write_text('proof')
        self.parent={'version':'bgp-plan-v1','devices':[{'id':'R1','asn':65001,'originate':[],'peers':[]}],'policies':[]}
    def frame(self,h,flow='pass',target='fail',quality='verified',blocked=()):
        def obs(status,prop,device):return {'status':status,'quality':quality,'tool':'lab_ping_tester','device':device,'property':prop,'expected':True,'evidence':[str(self.evidence)]}
        return a.seal({'scope':'case-scope','ir_sha256':h,'grader_status':'fail','full_pass':False,'blocked':list(blocked),
            'files':{str(self.evidence):a.sha(self.evidence)},'observations':{'flow':obs(flow,'traffic:0','H1'),'target':obs(target,'advertised:peer:prefix','R4')}})
    def test_preserved_flow_regression_rejects_even_target_fixed(self):
        d=a.decide(self.frame('a'),self.frame('b','fail','pass'),['target'])
        self.assertFalse(d['promote']);self.assertEqual(d['reason'],'regression');self.assertEqual(d['target_progress'],['target'])
    def test_verified_progress_can_promote_without_claiming_fullpass(self):
        d=a.decide(self.frame('a'),self.frame('b',target='pass'),['target'])
        self.assertTrue(d['promote']);self.assertFalse(d['full_pass'])
    def test_missing_or_coverage_retains_parent(self):
        for frame in (self.frame('b',target='pass',quality='unavailable'),self.frame('b',target='pass',blocked=['BF coverage'])):
            self.assertFalse(a.decide(self.frame('a'),frame,['target'])['promote'])
    def test_scope_and_evidence_tampering_reject(self):
        f=self.frame('b',target='pass');f['scope']='different-peer-or-case'
        self.assertEqual(a.decide(self.frame('a'),f,['target'])['reason'],'scope_mismatch')
        f=self.frame('b');self.evidence.write_text('changed')
        self.assertEqual(a.decide(self.frame('a'),f,['target'])['reason'],'evidence_hash_mismatch')
    def test_stale_binding_and_duplicate_writes_reject_before_render(self):
        wire={'version':a.atomic.VERSION,'actions':[{'op':'set_originate','device_id':'R1','prefixes':[p]} for p in ('192.168.1.0/24','192.168.3.0/24')]}
        before=deepcopy(self.parent)
        with self.assertRaises(PlanError):a.propose(self.parent,wire,a.bind(self.parent,'parent'))
        self.assertEqual(self.parent,before)
        binding=a.bind(self.parent,'parent');binding['parent_sha256']='stale'
        with self.assertRaisesRegex(PlanError,'Stale'):a.propose(self.parent,wire,binding)
    def test_noop_cycle_and_order_sensitive_hash(self):
        wire={'version':a.atomic.VERSION,'actions':[]}
        _,d=a.propose(self.parent,wire,a.bind(self.parent,'id'));self.assertEqual(d['reason'],'no_op')
        patch={'version':a.atomic.VERSION,'actions':[{'op':'set_asn','device_id':'R1','asn':64599}]}
        candidate=a.atomic.apply(self.parent,patch)
        _,d=a.propose(self.parent,patch,a.bind(self.parent,'id'),[a.ir_hash(candidate)]);self.assertEqual(d['reason'],'cycle')
        self.assertEqual(a.ir_hash({'b':1,'a':2}),a.ir_hash({'a':2,'b':1}))
        self.assertNotEqual(a.ir_hash({'rules':[1,2]}),a.ir_hash({'rules':[2,1]}))
    def test_observation_status_tampering_rejected(self):
        f=self.frame('b',target='pass');f['observations']['flow']['status']='fail'
        self.assertEqual(a.decide(self.frame('a'),f,['target'])['reason'],'evidence_hash_mismatch')

    def test_other_peer_scope_not_substitutable(self):
        c={'device':'R4','property':'advertised:x:p','expected':False}
        d=dict(c,property='advertised:y:p')
        self.assertNotEqual(a.property_key('same','export',c),a.property_key('same','export',d))
    def test_sender_empty_json_or_down_is_not_verified(self):
        file=Path(self.tmp.name)/'cmd.json'
        file.write_text(json.dumps({'returncode':0,'argv':['docker','exec','clab-a1-sixrouter-R4','show bgp ipv4 unicast neighbors 10.0.0.1 advertised-routes json'],'stdout':'{}'}))
        check={'device':'R4','property':'advertised:10.0.0.1:192.168.2.0/24','observed':{'advertised':False},'evidence':[str(file)]}
        with self.assertRaises(Exception):a._sender_quality(check)
        file.write_text(json.dumps({'returncode':0,'argv':['docker','exec','clab-a1-sixrouter-R4','show bgp ipv4 unicast neighbors 10.0.0.1 advertised-routes json'],'stdout':json.dumps({'advertisedRoutes':{},'totalPrefixCounter':0})}))
        self.assertFalse(a._sender_quality(check))  # no Established evidence

if __name__=='__main__':unittest.main()
