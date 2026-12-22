"""Mapped Batfish OUT probes with the current sender grader's origin scope.

No native advertisements are inferred. Nonorigin OUT actions are diagnostic,
not silently promoted to mandatory DENY assertions.
"""
import json
from ipaddress import IPv4Interface

def check(session,plan,topology,public):
    from pybatfish.datamodel.route import BgpRoute
    bindings=json.loads(session.q.bgpPeerConfiguration().answer().frame().to_json(orient='records',default_handler=str));rows=[]
    nodes={n.name:n for n in topology.nodes}
    prefixes=[str(IPv4Interface(nodes[h].interfaces[0].ipv4).network) for h in public['specification']['bgp'].get('deny_export_hosts',[])]
    for node in plan['devices']:
        for peer in node['peers']:
            if not peer['ipv4']:continue
            matched=[b for b in bindings if b['Node'].lower()==node['id'].lower() and str(b['Remote_IP'])==peer['address']]
            if len(matched)!=1:raise ValueError('Ambiguous actual peer to policy binding')
            binding=matched[0];policies=binding['Export_Policy']
            if not isinstance(policies,list) or len(policies)!=1:raise ValueError('Uncalibrated bound OUT policy list')
            local=next(str(topology.interfaces[a].ip) for link in topology.links for a,b in ((link.a,link.b),(link.b,link.a)) if a.node==node['id'] and str(topology.interfaces[b].ip)==peer['address'])
            for prefix in prefixes:
                route=BgpRoute(network=prefix,originatorIp=local,originType='igp',protocol='bgp',sourceProtocol='connected',nextHopIp=local,localPreference=100)
                raw=json.loads(session.q.testRoutePolicies(nodes=node['id'].lower(),policies=policies[0],direction='out',inputRoutes=[route]).answer().frame().to_json(orient='records',default_handler=str))
                valid=len(raw)==1 and raw[0].get('Node','').lower()==node['id'].lower() and raw[0].get('Policy_Name')==policies[0] and raw[0].get('Action') in ('PERMIT','DENY')
                required=prefix in node['originate'];action=raw[0]['Action'] if valid else None
                rows.append({'node':node['id'],'peer_id':peer['id'],'peer_ip':peer['address'],'direction':'out','prefix':prefix,'binding':binding,'required_policy_assertion':required,'expected':'DENY' if required else 'valid mapped diagnostic OUT action','observed':action,'status':'environment_error' if not valid else 'fail' if required and action!='DENY' else 'pass','raw':raw})
    return {'scope':'offline mapped policy probes only;not native advertisements or full acceptance','bindings':bindings,'checks':rows,'status':'environment_error' if any(r['status']=='environment_error' for r in rows) else 'fail' if any(r['status']=='fail' for r in rows) else 'pass'}
