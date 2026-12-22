"""Two predeclared fresh public-input diagnostics, no failed choices in payload."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
from a1_intent_routing import bgp_policy_table_update as codec
OUT=ROOT/'runs/bgp02-fresh-tables-20261124-01'
CID='dev_ebgp_prefix_02'
MODES=['vietnamese','public-spec']
PROMPT=('Return only the complete policy/origin tables matching the schema. Select the network decisions from the public operator request and topology. '
    'Originate lists must be complete for every device; empty lists are permitted. Supply every policy ID with complete ordered rules and an explicit default action. '
    'The displayed peering/bindings and interface addresses are fixed in this stage; the client does not infer prefix locations or policy actions. '
    'Pinned Batfish verification has calibrated exact connected-prefix origination; other origin forms remain unverified, not invalid FRR. '
    'This is fresh decision synthesis; no previous policy actions or originate lists are supplied.')


def request(mode):
    public,_,_,_=engine.common.load_public(ROOT,CID,'dev')
    parent=engine.common.read(ROOT/'runs/bgp02-grouped-feedback-20261124-01'/CID/'ir.json')
    initial=engine.common.read(engine.common.OUT/'initial'/(CID+'.json'))
    body=json.loads(initial['messages'][1]['content'])
    if mode=='public-spec':
        body.pop('intent');body['specification']=public['specification']
    elif mode!='vietnamese':raise ValueError('Unknown input mode')
    body['fixed_policy_bindings']=[{'device_id':d['id'],'asn':d['asn'],
        'peers':[{k:p[k] for k in ('id','address','remote_as','ipv4','import','export')} for p in d['peers']]}
        for d in parent['devices']]
    body['policy_ids']=[p['id'] for p in parent['policies']]
    initial['messages']=[{'role':'system','content':PROMPT},{'role':'user','content':json.dumps(body,ensure_ascii=False,separators=(',',':'))}]
    initial['format']=codec.schema(parent)
    return initial,parent


def prepare():
    if OUT.exists():raise RuntimeError('Preserve prior pair')
    import repair_bgp02_grouped as previous
    previous.engine.OUT=previous.OUT;previous.engine.checked()
    requests={m:request(m) for m in MODES}
    measures={m:engine.common.CorrectedGuard().measure(p[0]) for m,p in requests.items()}
    if not all(v['within_budget'] for v in measures.values()):raise RuntimeError('Fresh context overflow')
    OUT.mkdir();pair=[]
    for mode,(payload,parent) in requests.items():
        target=OUT/mode;target.mkdir();(target/CID).mkdir();engine.common.save(target/CID/'payload.json',payload)
        files=engine.common.source_hashes()
        paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/bgp_policy_table_update.py',
               ROOT/'tests/test_fresh_policy_tables.py',ROOT/'runs/bgp02-grouped-feedback-20261124-01'/CID/'ir.json',target/CID/'payload.json']
        files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
        engine.common.save(target/'manifest.json',{'version':codec.VERSION+'-fresh-'+mode,'max_calls':1,
            'scope':'fresh single-call diagnostic, fixed valid peering scope; not A2 repair or a paired B1/A1/A2 benchmark',
            'parents':{CID:'runs/bgp02-grouped-feedback-20261124-01/'+CID},'contexts':{CID:measures[mode]},'files':files,'primary_updated':False})
        (target/'manifest.sha256').write_text(engine.common.sha(target/'manifest.json')+'\n')
        pair.append({'mode':mode,'manifest_sha256':engine.common.sha(target/'manifest.json'),'context':measures[mode]})
    engine.common.save(OUT/'pair.json',{'planned_calls':2,'modes':pair,'report_both':True,'no_best_result_selection':True})
    print('Two fresh modes prepared;',measures,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    elif action in ('check','run') and len(sys.argv)==3 and sys.argv[2] in MODES:
        mode=sys.argv[2];engine.OUT=OUT/mode;engine.VERSION=codec.VERSION+'-fresh-'+mode
        parent=engine.common.read(ROOT/engine.checked()['parents'][CID]/'ir.json')
        if action=='check':print('Fresh diagnostic hashes verified;0generation')
        else:
            engine.common.contract.schema=lambda devices,repair=False:codec.schema(parent)
            engine.common.contract.materialize=codec.materialize
            engine.run(CID)
    else:raise SystemExit('Use prepare/check MODE/run MODE')
