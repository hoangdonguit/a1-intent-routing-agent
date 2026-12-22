"""Final bounded follow-up: real rejected transaction, same valid parent/options."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
OUT=ROOT/'runs/bgp02-rejected-transaction-20261124-01'
OLD=ROOT/'runs/bgp02-policy-cut-repair-20261124-01'
CID='dev_ebgp_prefix_02'
VERSION='rejected-transaction-feedback-v6'


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous attempt')
    engine.OUT=OLD;old=engine.checked();d=OLD/CID;summary=engine.common.read(d/'summary.json')
    if summary.get('error')!='Duplicate originated prefix':raise RuntimeError('Unexpected rejected transaction')
    parent=engine.common.read(ROOT/old['parents'][CID]/'ir.json');wire=engine.common.read(d/'wire.json')
    _,_,_,base=engine.common.load_public(ROOT,CID,'dev')
    try:engine.common.contract.materialize(wire,base,base,parent,True)
    except ValueError as exc:
        if str(exc)!=summary['error']:raise
    else:raise RuntimeError('Rejected transaction did not reproduce')
    request=engine.common.read(d/'payload.json');body=json.loads(request['messages'][-1]['content'])
    devices={n['id']:n for n in parent['devices']}
    body['last_transaction']={'applied':False,'raw_model_transaction':wire,
        'validator_error':summary['error'],'precondition_observations':[
            {'action_index':i,'prefix_already_in_current_plan':a['prefix'] in devices[a['device_id']]['originate']}
            for i,a in enumerate(wire.get('edits',{}).get('actions',[])) if a['op']=='add_origin_prefix'],
        'state_semantics':'The entire rejected transaction was rolled back. The assistant current_plan remains authoritative. Return a replacement transaction or complete plan. No automatic conversion or omission of model actions is performed.'}
    body['version']=VERSION
    request['messages'][-1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
    measured=engine.common.CorrectedGuard().measure(request)
    if not measured['within_budget']:raise RuntimeError('Final feedback exceeds unchanged context')
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request)
    files=dict(old['files'])
    paths=[Path(__file__),OLD/'manifest.json',d/'summary.json',d/'wire.json',d/'raw-response.json',OUT/CID/'payload.json']
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    old.update(version=VERSION,max_calls=1,scope='final call in v4-v6 batch; real validator rejection and28policy results, no historical verdict changes',
               contexts={CID:measured},files=files)
    engine.common.save(OUT/'manifest.json',old);(OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n')
    print('Final rejected-transaction call prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT;engine.VERSION=VERSION
        if action=='check':engine.checked();print('Final transaction-feedback hashes verified;0generation')
        elif action=='run':engine.run(CID)
        else:raise SystemExit('Use prepare/check/run')
