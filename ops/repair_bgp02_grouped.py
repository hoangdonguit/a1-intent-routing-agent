"""One follow-up from actual v3 native result, with all observed peer failures."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
from a1_intent_routing.grouped_export_feedback import payload,VERSION
from a1_intent_routing.bgp_hybrid_eval import load_case

OUT=ROOT/'runs/bgp02-grouped-feedback-20261124-01'
CID='dev_ebgp_prefix_02'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve prior attempt')
    import replay_projection_diagnostics as native
    native.checked();state=engine.common.read(native.OUT/'state.json')
    result_path=Path(state['completed'][CID+'--v3']['result'])
    result=engine.common.read(result_path)
    source=ROOT/'runs/compact-feedback-v3-dev-20261124-01'/CID
    parent=engine.common.read(source/'ir.json')
    initial=engine.common.read(engine.common.OUT/'initial'/(CID+'.json'))
    _,topology,_,_=load_case(ROOT,CID)
    request=payload(initial,'A2',parent,result,topology)
    measured=engine.common.CorrectedGuard().measure(request)
    if not measured['within_budget']:raise RuntimeError('Grouped feedback context exceeds fixed budget')
    files=engine.common.source_hashes()
    for p in [Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/grouped_export_feedback.py',
              ROOT/'tests/test_grouped_export_feedback.py',source/'ir.json',source/'summary.json',result_path]:
        files[str(p.relative_to(ROOT))]=engine.common.sha(p)
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request)
    files[str((OUT/CID/'payload.json').relative_to(ROOT))]=engine.common.sha(OUT/CID/'payload.json')
    engine.common.save(OUT/'manifest.json',{'version':VERSION,'scope':'one BGP02 saved-parent follow-up from full native errors; not a frozen A2 benchmark',
        'max_calls':1,'parents':{CID:str(source.relative_to(ROOT))},'contexts':{CID:measured},
        'native_result':str(result_path),'files':files,'primary_updated':False})
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n')
    print('Prepared one follow-up;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    engine.OUT=OUT;engine.VERSION=VERSION
    if action=='prepare':prepare()
    elif action=='check':engine.checked();print('Grouped-feedback plan verified;0generation')
    elif action=='run':engine.run(CID)
    else:raise SystemExit('Use prepare/check/run')
