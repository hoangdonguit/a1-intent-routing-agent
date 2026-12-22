"""One different-contract diagnostic, no action verbs and no solver defaults."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
from a1_intent_routing import bgp_policy_table_update as codec
OUT=ROOT/'runs/bgp02-policy-tables-20261124-01'
CID='dev_ebgp_prefix_02'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous diagnostic')
    import repair_bgp02_policycut as prior
    prior.engine.OUT=prior.OUT;old=prior.engine.checked()
    parent=engine.common.read(ROOT/old['parents'][CID]/'ir.json')
    request=engine.common.read(prior.OUT/CID/'payload.json')
    request['messages'][0]['content']=('Return only the JSON policy/origin tables matching the supplied schema. '
        'Every device needs a complete originate list; an empty list is allowed. Every existing policy ID needs complete ordered rules and an explicit default action. '
        'Choose these decisions to satisfy the original public intent and supplied observations. This is a complete table replacement, not add/remove actions. '
        'Device ASNs, peer addresses, remote ASNs, activation and bindings stay fixed to the current already-validated parent. '
        'The client preserves exactly your policy actions/defaults/origins and does not infer correct network choices.')
    request['format']=codec.schema(parent)
    measured=engine.common.CorrectedGuard().measure(request)
    if not measured['within_budget']:raise RuntimeError('New contract exceeds unchanged budget')
    # Lossless controls on known full-pass and failing model plans, no reference in payload.
    controls=[]
    for directory in ['runs/compact-feedback-v3-dev-20261124-01/dev_ebgp_prefix_01',old['parents'][CID]]:
        p=ROOT/directory;source=engine.common.read(p/'ir.json');candidate=codec.apply(source,codec.passthrough(source));assert candidate==source
        cid='dev_ebgp_prefix_01' if 'dev_ebgp_prefix_01' in directory else CID
        _,_,_,base=engine.common.load_public(ROOT,cid,'dev')
        configs=codec.render(candidate,base);assert configs=={x.stem:x.read_text() for x in (p/'configs').glob('*.conf')}
        controls.append({'source':directory,'IR_exact':True,'FRR_exact':True})
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request);engine.common.save(OUT/'controls.json',controls)
    files=engine.common.source_hashes()
    paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/bgp_policy_table_update.py',ROOT/'tests/test_bgp_policy_table_update.py',prior.OUT/'manifest.json',OUT/CID/'payload.json',OUT/'controls.json']
    paths += [ROOT/old['parents'][CID]/f for f in ['ir.json','summary.json']]
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    engine.common.save(OUT/'manifest.json',dict(old,version=codec.VERSION,max_calls=1,scope='one policy/origin table diagnostic; fixed peering scope, new output contract, not a paired benchmark',contexts={CID:measured},files=files))
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n');print('New table contract prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT;engine.VERSION=codec.VERSION
        if action=='check':engine.checked();print('Table contract hashes verified;0generation')
        elif action=='run':
            # Reuse the one-call logging/verifier engine, with a fixed new codec.
            parent=engine.common.read(ROOT/engine.checked()['parents'][CID]/'ir.json')
            engine.common.contract.schema=lambda devices,repair=False:codec.schema(parent)
            engine.common.contract.materialize=codec.materialize
            engine.run(CID)
        else:raise SystemExit('Use prepare/check/run')
