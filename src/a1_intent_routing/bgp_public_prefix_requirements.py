"""Typed public intent predicates, not configuration choices or oracle data.

This view is a structured-dev diagnostic input, not Vietnamese end-to-end
measurement. It disambiguates local availability from eBGP dissemination.
"""
from ipaddress import IPv4Interface
VERSION='public-bgp-prefix-predicates-v1'
def build(public,topology):
    spec=public['specification']['bgp'];nodes={n.name:n for n in topology.nodes};rows=[];facts=[]
    for host in spec['advertise_hosts']:
        node=nodes[host]
        if node.kind!='host' or len(node.interfaces)!=1:raise ValueError('Uncalibrated host LAN input')
        prefix=str(IPv4Interface(node.interfaces[0].ipv4).network)
        attached=[b.node if a.node==host else a.node for link in topology.links for a,b in [(link.a,link.b)] if host in (a.node,b.node)]
        if len(attached)!=1 or nodes[attached[0]].kind!='router':raise ValueError('Ambiguous public host attachment')
        forbidden=host in spec.get('deny_export_hosts',[])
        rows.append({'host':host,'prefix':prefix,'local_source_availability_required':True,'remote_BGP_learning_required':not forbidden,'must_not_be_advertised_over_any_eBGP_session':forbidden})
        facts.append({'host':host,'prefix':prefix,'physically_attached_router':attached[0]})
    return {'version':VERSION,'input_mode':'structured public predicates diagnostic;not original Vietnamese end-to-end score',
        'prefix_requirements':rows,'public_attachment_facts':facts,
        'coverage_facts':[{'router':n.name,'exact_connected_prefixes':sorted({str(IPv4Interface(i.ipv4).network) for i in n.interfaces})} for n in topology.nodes if n.kind=='router'],
        'semantics':'Requiring a LAN to exist at its source does not grant permission to advertise it to remote peers. These are public requirements/facts, not required FRR commands. All policy/originate choices are still made by the model.'}
