"""Read-only explanatory witnesses for a strict prefix-list/route-map subset.

Not a routing solver or grader. Unknown policy features yield unavailable,
never a favorable decision. Decisions describe candidate policy only.
Semantics: https://docs.frrouting.org/en/latest/routemap.html and filter.html.
"""
from ipaddress import IPv4Network
import re
VERSION='candidate-bgp-policy-witness-v1'


def export_witnesses(text,prefixes):
    lists={};maps={};peers=[];current=None;unsupported=set()
    for number,line in enumerate(text.splitlines(),1):
        s=line.strip();w=s.split()
        if not s or s.startswith(('!','#')):continue
        match=re.fullmatch(r'ip prefix-list (\S+) seq (\d+) (permit|deny) (\S+)(.*)',s)
        if match:
            name,seq,decision,prefix,tail=match.groups()
            try:
                network=IPv4Network(prefix);bounds=tail.split();low=network.prefixlen;high=network.prefixlen
                if len(bounds)%2 or any(bounds[i] not in ('ge','le') for i in range(0,len(bounds),2)):raise ValueError()
                if bounds:
                    low=network.prefixlen;high=32
                    for i in range(0,len(bounds),2):
                        if bounds[i]=='ge':low=int(bounds[i+1])
                        else:high=int(bounds[i+1])
                if not network.prefixlen<=low<=high<=32:raise ValueError()
                lists.setdefault(name,{})[int(seq)]={'decision':decision,'network':network,'low':low,'high':high,'line':number,'statement':s}
            except ValueError:unsupported.add('prefix-list:'+name)
            continue
        match=re.fullmatch(r'route-map (\S+) (permit|deny) (\d+)',s)
        if match:
            name,decision,seq=match.groups();current=(name,int(seq))
            if int(seq) in maps.get(name,{}):unsupported.add('route-map:'+name)
            maps.setdefault(name,{})[int(seq)]={'decision':decision,'matches':[],'line':number,'statement':s};continue
        if s in ('exit','end','exit-address-family'):current=None;continue
        if current:
            if w[:4]==['match','ip','address','prefix-list'] and len(w)==5:maps[current[0]][current[1]]['matches'].append(w[4])
            else:unsupported.add('route-map:'+current[0]);current=None
        match=re.fullmatch(r'neighbor (\S+) route-map (\S+) out',s)
        if match:peers.append({'peer':match[1],'route_map':match[2],'attachment_line':number})
    results=[]
    for attachment in peers:
        name=attachment['route_map']
        for prefix in prefixes:
            query=IPv4Network(prefix);steps=[];decision=None;unavailable=None
            if name not in maps or 'route-map:'+name in unsupported:unavailable='undefined or unsupported route-map'
            else:
                for seq,entry in sorted(maps[name].items()):
                    matched=True
                    if len(entry['matches'])>1:unavailable='multiple match clauses not calibrated';break
                    for pname in entry['matches']:
                        if pname not in lists or 'prefix-list:'+pname in unsupported:unavailable='undefined or unsupported prefix-list';break
                        verdict='deny';hit=None
                        for pseq,rule in sorted(lists[pname].items()):
                            if query.subnet_of(rule['network']) and rule['low']<=query.prefixlen<=rule['high']:
                                verdict=rule['decision'];hit={'seq':pseq,'line':rule['line'],'statement':rule['statement']};break
                        steps.append({'prefix_list':pname,'decision':verdict,'matched_rule':hit});matched &= verdict=='permit'
                    if unavailable:break
                    steps.append({'route_map_seq':seq,'line':entry['line'],'statement':entry['statement'],'matched':matched})
                    if matched:decision=entry['decision'];break
                if decision is None and unavailable is None:decision='deny'
            results.append({**attachment,'prefix':prefix,'candidate_export_decision':decision if not unavailable else None,'unavailable':unavailable,'trace':steps})
    return results


def candidate_diagnostics(configs,public,prefixes):
    topology=public['topology'];lans=topology['directly_connected_host_lans'];peers=topology['inter_as_physical_peers'];result={}
    for node,text in configs.items():
        declared=re.findall(r'^\s*network (\S+)\s*$',text,re.M)
        result[node]={'public_local_host_lans':lans[node],'candidate_networks':declared,
                      'public_local_lans_not_declared':[x for x in lans[node] if x['network'] not in declared],
                      'public_physical_peers':peers[node],'export_policy_witnesses':export_witnesses(text,prefixes)}
    return {'version':VERSION,'scope':'Read-only candidate facts and export-rule traces, not required routes or a config repair. Missing network declarations alone are not a universal invalidity rule.','devices':result}
