"""Replay known incomplete patch, then at most one new atomic-v2 proposal."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_ab_evidence_repair as last
import continue_fresh_bgp_global as previous
import fresh_bgp_dev as r
from a1_intent_routing import bgp_obligations as obligations,bgp_object_transaction as atomic,bgp_patch_acceptance as admission
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-obligation-study-20261207-01'

def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Frozen input changed:'+p)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve study')
    old=last.check();state=r.read(previous.OUT/'state.json');c=state['cases'][previous.CID];parent,frame=r.assert_parent(c)
    if state.get('inflight') or state['restore']['status']!='pass':raise RuntimeError('Parent run unsafe')
    if admission.ir_hash(parent)!=old['parent_sha256']:raise RuntimeError('Real parent changed')
    latest_patch=r.read(last.OUT/'patch.json');latest=atomic.apply(parent,latest_patch)
    if latest!=r.read(last.OUT/'candidate-ir.json'):raise RuntimeError('Latest patch provenance mismatch')
    public,_,topology,base=r.public_data(previous.CID)
    OUT.mkdir();before=obligations.check(parent,public,topology,base,OUT/'parent/configs')
    replay=obligations.check(latest,public,topology,base,OUT/'replay/configs')
    delta=obligations.compare(before,replay,latest_patch,parent,latest)
    probes=r.read(last.OUT/'offline-batfish/export-policy-probes.json')
    for probe in probes:
        row=next(v for v in replay['rows'] if v['id']=='OUT:'+probe['node']+':'+probe['address']+':out:'+probe['prefix'])
        if row['observed'].upper()!=probe['observed'] or probe['status']!='fail':raise RuntimeError('Policy witness/Batfish calibration mismatch')
    old_gaps=r.read(last.OUT/'offline-batfish/verification/bgp-origination-coverage.json')['gaps']
    if {(g['device'],g['prefix']) for g in old_gaps}!={(v['device'],v['prefix']) for v in replay['rows'] if v['family']=='ORIGINATION'}:raise RuntimeError('Coverage checker mismatch')
    if replay['counts']['IN'].get('open')!=1 or replay['counts']['OUT'].get('open')!=14 or replay['counts']['ORIGINATION'].get('coverage_blocked')!=15 or len(delta['unhelpful_unchanged_actions'])!=6:raise RuntimeError('Known patch replay regression')
    r.save(OUT/'parent-ledger.json',before);r.save(OUT/'replay-ledger.json',replay);r.save(OUT/'replay-delta.json',delta)
    r.save(OUT/'replay-calibration.json',{'status':'pass','IN_left':'R1 applying IN to routes from R6 at10.6.6.1','OUT_confirmed_against_saved_Batfish_probes':14,'origin_gaps_match_existing_guard':15,'noops_leaving_coverage_open':6,'method_is_not_grader':True})
    payload=deepcopy(r.read(previous.OUT/'initial'/previous.CID/'payload.json'));payload['options']['num_predict']=4096
    payload['format']=atomic.schema(set(base));payload['messages'][0]['content']=(ROOT/'prompts/bgp-obligations-atomic-v1.txt').read_text().strip()
    body=obligations.compact_feedback(before,replay)
    # Facts only: do not read or supply diagnostic B configuration/map.
    body['AB_evidence']={'scope':'diagnostic only,not parent/configuration answer','A_native_fail':13,'B_native_fail':0,'same_sent_prefix_accepted_only_B_directions':[['R1','R2','192.168.1.0/24'],['R1','R6','192.168.1.0/24'],['R6','R1','192.168.3.0/24'],['R6','R5','192.168.3.0/24']],'H2_source_preserved':True,'H2_advertised_B_directions':0,'Batfish_B':'not_run'}
    binding=admission.bind(parent,c['parent_id'])
    payload['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'current_ir':parent},separators=(',',':'))},{'role':'user','content':json.dumps(body,separators=(',',':'))}]
    if 'DIAG_AB_IMPORT_ONLY' in json.dumps(payload):raise RuntimeError('Diagnostic config leaked')
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context exceeds fixed budget:'+json.dumps(context))
    r.save(OUT/'payload.json',payload);r.save(OUT/'feedback.json',body);r.save(OUT/'context.json',context);r.save(OUT/'binding.json',binding);r.save(OUT/'parent-ir.json',parent);r.save(OUT/'parent-frame.json',frame)
    r.save(OUT/'seen-before.json',list(dict.fromkeys(c['seen']+[admission.ir_hash(latest)])))
    paths=[Path(__file__),ROOT/'src/a1_intent_routing/bgp_obligations.py',ROOT/'src/a1_intent_routing/bgp_offline_policy_probes.py',ROOT/'tests/test_bgp_obligations.py',ROOT/'prompts/bgp-obligations-atomic-v1.txt',last.OUT/'manifest.json',last.OUT/'patch.json',last.OUT/'candidate-ir.json',last.OUT/'offline-batfish/export-policy-probes.json',last.OUT/'offline-batfish/verification/bgp-origination-coverage.json',previous.OUT/'state.json',Path(c['parent_ir']),Path(c['parent_frame']),*map(Path,frame['files'])]
    paths += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'src/a1_intent_routing/bgp_object_transaction.py',ROOT/'src/a1_intent_routing/bgp_origin_coverage.py',ROOT/'src/a1_intent_routing/bgp_policy_trace.py',ROOT/'src/a1_intent_routing/bgp_public_precheck.py',ROOT/'results/bgp-import-ab-20261207/completed.json',*OUT.rglob('*.json'),*OUT.rglob('*.conf')]
    r.save(OUT/'manifest.json',{'version':obligations.VERSION,'scope':'one dev diagnostic proposal;unchanged primary/grader','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':c['parent_sha256'],'source_parent':c['parent_ir'],'source_frame':c['parent_frame'],'codec':atomic.VERSION,'acceptor':admission.VERSION,'readiness_notes':'IN attachments diagnostic-completion;OUT policy assertion scope follows declared origins;native14advertisements and full grader still required','files':{str(p):r.sha(p) for p in paths if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n')
    print('Replay passed:IN1/OUT14/coverage15. One call prepared',json.dumps(context))

def evaluate_offline():
    check();generation=r.read(OUT/'summary.json');outcome={'scope':'offline readiness only;not full pass','parent_promoted':False,'model_calls':1,'native_deploys':0,'generation':generation,'status':'blocked_before_native'}
    if generation.get('gate')!='codec_render_only' or generation['status']!='pass':r.save(OUT/'outcome.json',outcome);return
    parent=r.read(OUT/'parent-ir.json');patch=r.read(OUT/'patch.json');candidate,early=admission.propose(parent,patch,r.read(OUT/'binding.json'),r.read(OUT/'seen-before.json'))
    if early or candidate!=r.read(OUT/'candidate-ir.json'):raise RuntimeError('Candidate replay mismatch')
    public,_,topology,base=r.public_data(previous.CID)
    report=obligations.check(candidate,public,topology,base,OUT/'offline/configs')
    r.save(OUT/'candidate-ledger.json',report);r.save(OUT/'candidate-delta.json',obligations.compare(r.read(OUT/'parent-ledger.json'),report,patch,parent,candidate))
    outcome.update(ledger_counts=report['counts'],blockers=report['blockers'],offline_ready=report['offline_ready'])
    if not report['offline_ready']:r.save(OUT/'outcome.json',outcome);print('Offline blocked',report['counts']);return
    from a1_intent_routing.verifiers import syntax_checker,Evidence
    with acquire(ROOT):
        syntax=syntax_checker({n:OUT/'configs'/(n+'.conf') for n in base},topology,r.read(ROOT/'labs/sixrouter/images.lock.json'),Evidence(OUT/'offline/syntax')).to_dict();r.save(OUT/'offline/syntax.json',syntax);outcome['syntax_status']=syntax['status']
        if syntax['status']=='pass':
            from a1_intent_routing.bgp_hybrid_eval import load_case
            from a1_intent_routing.contracts import CaseOracle
            from a1_intent_routing.batfish import verify
            from a1_intent_routing.bgp_offline_policy_probes import check as policy_probes
            _,_,_,d=load_case(ROOT,previous.CID);raw=r.read(d/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
            try:
                bf=verify(topology,oracle,{n:OUT/'configs'/(n+'.conf') for n in base},OUT/'offline/batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]));r.save(OUT/'offline/batfish-report.json',bf);outcome['batfish_status']=bf['status']
                from pybatfish.client.session import Session
                session=Session(host='127.0.0.1',timeout=15);session.set_network('a1-intent-routing');session.set_snapshot(bf['snapshot_name'])
                probes=policy_probes(session,candidate,topology,public);r.save(OUT/'offline/export-policy-probes.json',probes);outcome['policy_probes_status']=probes['status']
                if bf['status']=='pass' and probes['status']=='pass':outcome['status']='offline_ready_for_one_native_lab'
            except Exception as exc:outcome['offline_tool_error']=str(exc)
    r.save(OUT/'outcome.json',outcome);print('Offline outcome',outcome['status'])

def run():
    check();original=last.OUT;last.OUT=OUT
    try:last.run()  # same one-call streaming, tokenizer/digest and atomic-v2 checks
    finally:last.OUT=original
    evaluate_offline()

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Obligation study hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
