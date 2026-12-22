"""One localised object repair after actual mapped policy queries, no retries."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import probe_compact_feedback as engine
import probe_fresh_tables_4b as model
from a1_intent_routing import single_policy_update as codec
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.run_lock import acquire
from pybatfish.client.session import Session
from pybatfish.datamodel.route import BgpRoute
OUT=ROOT/'runs/bgp02-one-policy-4b-20261125-01'
CID=model.CID


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous diagnostic')
    source=ROOT/'runs/bgp02-fresh-4b-repair-20261124-01'
    engine.OUT=source;engine.checked();d=source/CID
    parent=engine.common.read(d/'ir.json');bf=engine.common.read(d/'batfish.json')
    public,_,topology,_=engine.common.load_public(ROOT,CID,'dev')
    node=parent['devices'][0];peer=node['peers'][0];policy=next(p for p in parent['policies'] if p['id']==peer['export'])
    from ipaddress import IPv4Interface
    prefixes=sorted({str(IPv4Interface(n.interfaces[0].ipv4).network) for n in topology.nodes if n.name in
        {t['destination']['node'] for t in public['specification']['traffic']}})
    observations=[]
    with acquire(ROOT):
        session=Session(host='127.0.0.1',timeout=15);session.set_network('a1-intent-routing');session.set_snapshot(bf['snapshot_name'])
        bindings=json.loads(session.q.bgpPeerConfiguration().answer().frame().to_json(orient='records',default_handler=str))
        match=[b for b in bindings if b['Node'].lower()==node['id'].lower() and str(b['Remote_IP'])==peer['address']]
        if len(match)!=1 or len(match[0]['Export_Policy'])!=1:raise RuntimeError('Uncalibrated binding')
        binding=match[0];local=str(binding['Local_IP'])
        for prefix in prefixes:
            route=BgpRoute(network=prefix,originatorIp=local,originType='igp',protocol='bgp',sourceProtocol='connected',nextHopIp=local,localPreference=100)
            rows=json.loads(session.q.testRoutePolicies(nodes=node['id'].lower(),policies=binding['Export_Policy'][0],direction='out',inputRoutes=[route]).answer().frame().to_json(orient='records',default_handler=str))
            if len(rows)!=1 or rows[0]['Action'] not in ('PERMIT','DENY'):raise RuntimeError('Invalid policy evidence')
            matched=next((r for r in policy['rules'] if r['prefix']==prefix),None)
            observations.append({'prefix':prefix,'mapped_policy_action':rows[0]['Action'],'IR_matching_rule_id':matched['id'] if matched else None,
                                 'IR_selected_branch':'rule' if matched else 'default','raw_policy_result':rows})
    bound=[{'device_id':n['id'],'peer_id':p['id']} for n in parent['devices'] for p in n['peers'] if p['export']==policy['id']]
    if not all(o['mapped_policy_action']=='DENY' and o['IR_selected_branch']=='default' for o in observations):raise RuntimeError('Expected localized default cut')
    request=engine.common.read(model.OUT/CID/'payload.json')
    public_message=request['messages'][1]
    request['messages']=[{'role':'system','content':'Return one complete replacement policy object matching the schema, selecting an existing policy ID. Ordered rules use first exact prefix match, otherwise the explicit default action applies. The client applies only your selected object unchanged; all device/peer/originate objects remain fixed. Repair the observed failure while retaining all original public requirements.'},public_message,
        {'role':'assistant','content':json.dumps({'current_policies':parent['policies']},ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':json.dumps({'status':'fail','location':{'policy_id':policy['id'],'field':'default','direction':'export'},
            'bound_peers':bound,'observations':observations,'public_constraint':'The H1/H3 traffic remains required, and H2 must not be exported. No requirement that every peer permit every allowed prefix is inferred.',
            'evidence_scope':'Two actual mapped OUT-policy queries; IR branch localization is explanatory, not native advertised-routes or full reachability proof.'},ensure_ascii=False,separators=(',',':'))}]
    request['format']=codec.schema(parent);measured=ContextGuard(ROOT).measure(request)
    if not measured['within_budget']:raise RuntimeError('Localized feedback exceeds unchanged context')
    OUT.mkdir();(OUT/CID).mkdir();engine.common.save(OUT/CID/'payload.json',request);engine.common.save(OUT/'policy-probe.json',{'binding':binding,'observations':observations})
    files=engine.common.source_hashes();paths=[Path(__file__),ROOT/'ops/probe_compact_feedback.py',ROOT/'src/a1_intent_routing/single_policy_update.py',
        ROOT/'tests/test_single_policy_update.py',d/'ir.json',d/'summary.json',d/'batfish.json',OUT/'policy-probe.json',OUT/CID/'payload.json']
    files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    engine.common.save(OUT/'manifest.json',{'version':codec.VERSION,'scope':'one localised policy-object diagnostic,changed repair contract,not standard A2 benchmark',
        'max_calls':1,'parents':{CID:str(d.relative_to(ROOT))},'contexts':{CID:measured},'files':files,'model':model.TAG,'model_digest':model.DIGEST,'primary_updated':False})
    (OUT/'manifest.sha256').write_text(engine.common.sha(OUT/'manifest.json')+'\n');print('Localized object repair prepared;',measured,flush=True)


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT;engine.VERSION=codec.VERSION;engine.checked()
        if action=='check':print('Single-policy diagnostic hashes verified;0generation')
        elif action=='run':
            engine.common.contract.MODEL=model.TAG;engine.common.contract.MODEL_DIGEST=model.DIGEST
            engine.common.CorrectedGuard=lambda:ContextGuard(ROOT)
            parent=engine.common.read(ROOT/engine.checked()['parents'][CID]/'ir.json')
            engine.common.contract.schema=lambda devices,repair=False:codec.schema(parent)
            engine.common.contract.materialize=codec.materialize
            engine.run(CID)
        else:raise SystemExit('Use prepare/check/run')
