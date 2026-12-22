"""One additional repair using28 actual policy query results; no generation retries."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
from a1_intent_routing.policy_cut_feedback import payload,VERSION
from a1_intent_routing.bgp_hybrid_eval import load_case
OUT=ROOT/'runs/bgp02-policy-cut-repair-20261124-01'
CID='dev_ebgp_prefix_02'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous attempt')
    source=ROOT/'runs/bgp02-grouped-feedback-20261124-01'/CID
    import repair_bgp02_grouped as previous
    previous.engine.OUT=previous.OUT;previous.engine.checked()
    parent=engine.common.read(source/'ir.json');probe=engine.common.read(source/'policy-cut/summary.json')
    if len(probe['rows'])!=28 or not probe['all_deny']:raise RuntimeError('Expected observed policy cut')
    result={'status':'environment_error','reports':[engine.common.read(source/f) for f in ['syntax.json','scope.json','batfish.json']]}
    initial=engine.common.read(engine.common.OUT/'initial'/(CID+'.json'))
    _,topology,_,_=load_case(ROOT,CID)
    request=payload(initial,'A2',parent,result,topology,probe);measured=engine.common.CorrectedGuard().measure(request)
    if not measured['within_budget']:raise RuntimeError('Context exceeds unchanged budget')
    files=engine.common.source_hashes()
    paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/policy_cut_feedback.py',ROOT/'tests/test_policy_cut_feedback.py']
    paths += [p for p in source.rglob('*') if p.is_file()]
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request)
    files[str((OUT/CID/'payload.json').relative_to(ROOT))]=engine.common.sha(OUT/CID/'payload.json')
    engine.common.save(OUT/'manifest.json',{'version':VERSION,'max_calls':1,'scope':'one follow-up to v4, actual policy query feedback,not standard A2 benchmark',
        'parents':{CID:str(source.relative_to(ROOT))},'contexts':{CID:measured},'files':files,'primary_updated':False})
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n')
    print('One measured-policy follow-up prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    engine.OUT=OUT;engine.VERSION=VERSION
    if action=='prepare':prepare()
    elif action=='check':engine.checked();print('Measured-policy diagnostic hashes verified;0generation')
    elif action=='run':engine.run(CID)
    else:raise SystemExit('Use prepare/check/run')
