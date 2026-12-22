"""One model-only dev diagnostic versus saved fresh7B Vietnamese request."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
from a1_intent_routing import bgp_policy_table_update as codec
from a1_intent_routing.context import ContextGuard
OUT=ROOT/'runs/bgp02-fresh-tables-4b-20261124-01'
CID='dev_ebgp_prefix_02'
TAG='qwen3:4b-instruct-2507-q4_K_M'
DIGEST='0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous model diagnostic')
    source=ROOT/'runs/bgp02-fresh-tables-20261124-01/vietnamese'
    engine.OUT=source;old=engine.checked()
    request=engine.common.read(source/CID/'payload.json');request['model']=TAG
    measured=ContextGuard(ROOT).measure(request)
    if not measured['within_budget']:raise RuntimeError('4B context overflow')
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request)
    files=engine.common.source_hashes()
    paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/bgp_policy_table_update.py',source/'manifest.json',
        source/CID/'payload.json',source/CID/'summary.json',OUT/CID/'payload.json']
    paths += [ROOT/old['parents'][CID]/'ir.json']
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    engine.common.save(OUT/'manifest.json',dict(old,version=codec.VERSION+'-fresh-4b-model-control',
        scope='one fresh VI model-only comparison; model family/tokenizer differ, settings/schema/public input unchanged; no primary updates',
        model=TAG,model_digest=DIGEST,max_calls=1,contexts={CID:measured},files=files))
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n');print('4B model control prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT;engine.VERSION=codec.VERSION+'-fresh-4b-model-control'
        engine.checked()
        if action=='check':print('4B model control hashes verified;0generation')
        elif action=='run':
            engine.common.contract.MODEL=TAG;engine.common.contract.MODEL_DIGEST=DIGEST
            engine.common.CorrectedGuard=lambda:ContextGuard(ROOT)
            parent=engine.common.read(ROOT/engine.checked()['parents'][CID]/'ir.json')
            engine.common.contract.schema=lambda devices,repair=False:codec.schema(parent)
            engine.common.contract.materialize=codec.materialize
            engine.run(CID)
        else:raise SystemExit('Use prepare/check/run')
