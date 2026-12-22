"""Read-only Batfish mapped OUT-policy checks for the saved grouped candidate."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import run_dev_hybrid as common
from a1_intent_routing.run_lock import acquire
from pybatfish.client.session import Session
from pybatfish.datamodel.route import BgpRoute
from ipaddress import IPv4Interface


def main():
    out=ROOT/'runs/bgp02-grouped-feedback-20261124-01/dev_ebgp_prefix_02'
    bf=common.read(out/'batfish.json');plan=common.read(out/'ir.json');d=out/'policy-cut'
    if d.exists():raise RuntimeError('Preserve completed probe')
    _,_,topology,_=common.load_public(ROOT,'dev_ebgp_prefix_02','dev')
    prefixes=[str(IPv4Interface(n.interfaces[0].ipv4).network) for n in topology.nodes if n.name in ('H1','H3')]
    with acquire(ROOT):
        d.mkdir();session=Session(host='127.0.0.1',timeout=15)
        session.set_network('a1-intent-routing');session.set_snapshot(bf['snapshot_name'])
        frame=session.q.bgpPeerConfiguration().answer().frame()
        bindings=json.loads(frame.to_json(orient='records',default_handler=str));common.save(d/'peer-bindings.json',bindings);rows=[]
        for node in plan['devices']:
            for peer in node['peers']:
                match=[b for b in bindings if b['Node'].lower()==node['id'].lower() and str(b['Remote_IP'])==peer['address']]
                if len(match)!=1:raise RuntimeError('Ambiguous mapped peer')
                policies=match[0]['Export_Policy']
                if not isinstance(policies,list) or len(policies)!=1:raise RuntimeError('Unsupported policy binding')
                local=str(match[0]['Local_IP'])
                for prefix in prefixes:
                    route=BgpRoute(network=prefix,originatorIp=local,originType='igp',protocol='bgp',sourceProtocol='connected',nextHopIp=local,localPreference=100)
                    answer=session.q.testRoutePolicies(nodes=node['id'].lower(),policies=policies[0],direction='out',inputRoutes=[route]).answer().frame()
                    raw=json.loads(answer.to_json(orient='records',default_handler=str))
                    if len(raw)!=1 or raw[0]['Action'] not in ('PERMIT','DENY'):raise RuntimeError('Unrecognized policy result')
                    f=d/(node['id']+'-'+peer['id']+'-'+prefix.replace('/','_')+'.json')
                    common.save(f,{'binding':match[0],'input_prefix':prefix,'direction':'out','rows':raw})
                    rows.append({'device_id':node['id'],'peer_id':peer['id'],'policy_id':peer['export'],'prefix':prefix,'action':raw[0]['Action'],'evidence':str(f)})
        common.save(d/'summary.json',{'tool':'batfish_bound_policy_probe','snapshot':bf['snapshot_name'],'prefixes':prefixes,'rows':rows,
            'all_deny':all(x['action']=='DENY' for x in rows),'scope':'Actual mapped OUT policies on supplied routes; not native advertised-routes or universal reachability proof'})
        print('Policy probe',len(rows),'observations; DENY',sum(x['action']=='DENY' for x in rows))


if __name__=='__main__':main()
