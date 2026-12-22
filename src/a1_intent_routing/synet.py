"""Public structured input -> SyNET facts; solver decisions -> FRR. No routing search."""
from ipaddress import IPv4Interface
import json

COMMIT='8d5c424ef4395cf6003b7a1846c03a16fd6bdc20'


class Unsupported(ValueError): pass
class AdapterError(ValueError): pass


def fact(name,*args,positive=True):
    return ('+' if positive else '-')+name+'('+', '.join(json.dumps(x) for x in args)+').'


def encode(topology,public,base):
    if public['allowed_protocols']!=['static']:
        raise Unsupported('OSPF-only exclusion and BGP/prefix rendering not yet verified')
    routers={n.name:n for n in topology.nodes if n.kind=='router'}
    hosts={n.name:n for n in topology.nodes if n.kind=='host'}
    interfaces=topology.interfaces
    facts=[fact('SetNode',n) for n in sorted(routers)]
    networks={}
    peers={}
    for link in topology.links:
        a,b=link.a,link.b
        if a.node in routers and b.node in routers:
            ai=a.node+'_'+a.interface;bi=b.node+'_'+b.interface
            facts.extend((fact('SetInterface',a.node,ai),fact('SetInterface',b.node,bi),fact('SetLink',ai,bi)))
            peers[(a.node,b.node)]=str(interfaces[b].ip);peers[(b.node,a.node)]=str(interfaces[a].ip)
        else:
            r,h=(a,b) if a.node in routers else (b,a)
            if h.node not in hosts: raise AdapterError('Only router-router/router-host links supported')
            networks[h.node]=str(interfaces[h].network)
            facts.append(fact('SetNetwork',r.node,h.node))
    # Fixed public base routes are facts. Never inspect solution or oracle.
    for node,text in base.items():
        for line in text.splitlines():
            words=line.split()
            if words[:2]==['ip','route']:
                if len(words)!=4: raise Unsupported('Base route syntax outside verified subset')
                nets=[name for name,prefix in networks.items() if prefix==words[2]]
                hops=[dst for (src,dst),ip in peers.items() if src==node and ip==words[3]]
                if len(nets)!=1 or len(hops)!=1: raise Unsupported('Base route not expressible as connected network/node tuple')
                facts.append(fact('SetStaticRoute',nets[0],node,hops[0]))
            elif words[:1]==['router']: raise Unsupported('Unexpected protocol in static base')
    requirements=[]
    for c in public['traffic']:
        path=c['required_path']
        if not c['reachability'] or not path or c['ecmp']!='all_paths':
            raise Unsupported('Only positive explicit all_paths intents verified')
        if path[-1] not in networks or path[0] not in hosts: raise AdapterError('Path endpoints must be hosts')
        # This is the requested path supplied by the operator, never a computed solution.
        for src,dst in zip(path[1:-2],path[2:-1]):
            if (src,dst) not in peers: raise AdapterError('Requested path is not adjacent')
            requirements.append(fact('Fwd',path[-1],src,dst,'static'))
            # static stratum has no physical-edge constraint: constrain all alternatives
            # for required forwarding points so an extra branch cannot satisfy all_paths.
            for other in routers:
                if other!=dst: requirements.append(fact('Fwd',path[-1],src,other,'static',positive=False))
    if not requirements: raise Unsupported('Empty requirements')
    return '\n'.join(facts)+'\n','\n'.join(requirements)+'\n',{'networks':networks,'peers':[{ 'source':s,'destination':d,'ip':ip} for (s,d),ip in peers.items()]}


def render(model,mapping,base):
    if model.get('ospf_costs'): raise Unsupported('OSPF output rendering unverified')
    peers={(r['source'],r['destination']):r['ip'] for r in mapping['peers']}
    configs=dict(base)
    for node,entries in model['static_routes'].items():
        if node not in configs: raise AdapterError('Unknown solver router')
        lines=[]
        for network,source,destination in entries:
            if source!=node or network not in mapping['networks'] or (source,destination) not in peers:
                raise AdapterError('Solver output contains non-adjacent or unmapped static tuple')
            line=f"ip route {mapping['networks'][network]} {peers[(source,destination)]}"
            if line not in configs[node].splitlines(): lines.append(line)
        configs[node]+='\n'+'\n'.join(sorted(set(lines)))+'\n'
    return configs
