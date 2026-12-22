"""One A2 follow-up to the fresh4B candidate, using current public-guard failures."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
import probe_fresh_tables_4b as source
from a1_intent_routing import bgp_policy_table_update as codec
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.bgp_public_precheck_v3 import audit,PROFILE
OUT=ROOT/'runs/bgp02-fresh-4b-repair-20261124-01'
CID=source.CID


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous repair')
    engine.OUT=source.OUT;engine.checked()
    d=source.OUT/CID;parent=engine.common.read(d/'ir.json')
    public,_,topology,_=engine.common.load_public(ROOT,CID,'dev')
    guard=audit(parent,public,topology,profile=PROFILE)
    if guard['status']!='fail':raise RuntimeError('Expected evidenced public necessary failure')
    initial=engine.common.read(d/'payload.json')
    initial['messages'] += [{'role':'assistant','content':json.dumps(engine.common.read(d/'wire.json'),ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':json.dumps({'status':'fail','tool':'public_necessary_guard','errors':guard['errors'],
            'instruction':'The previous complete tables failed. Return complete corrected policy/origin tables matching the same schema. Preserve public intent and already satisfied constraints; the client does not infer replacements. These necessary checks are not a full verifier pass.'},ensure_ascii=False,separators=(',',':'))}]
    measured=ContextGuard(ROOT).measure(initial)
    if not measured['within_budget']:raise RuntimeError('4B repair context exceeds unchanged budget')
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',initial);engine.common.save(OUT/'guard.json',guard)
    files=engine.common.source_hashes();paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'ops/probe_fresh_tables_4b.py',
        d/'payload.json',d/'wire.json',d/'ir.json',d/'summary.json',d/'batfish.json',OUT/'guard.json',OUT/CID/'payload.json']
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    engine.common.save(OUT/'manifest.json',{'version':'fresh4b-table-repair-v1','scope':'one saved-initial A2 repair,not paired72comparison',
        'max_calls':1,'parents':{CID:str(d.relative_to(ROOT))},'contexts':{CID:measured},'files':files,'model':source.TAG,'model_digest':source.DIGEST,'primary_updated':False})
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n');print('4Brepair prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT;engine.VERSION='fresh4b-table-repair-v1';engine.checked()
        if action=='check':print('4Brepair source/input hashes verified;0generation')
        elif action=='run':
            engine.common.contract.MODEL=source.TAG;engine.common.contract.MODEL_DIGEST=source.DIGEST
            engine.common.CorrectedGuard=lambda:ContextGuard(ROOT)
            parent=engine.common.read(ROOT/engine.checked()['parents'][CID]/'ir.json')
            engine.common.contract.schema=lambda devices,repair=False:codec.schema(parent)
            engine.common.contract.materialize=codec.materialize
            engine.run(CID)
        else:raise SystemExit('Use prepare/check/run')
