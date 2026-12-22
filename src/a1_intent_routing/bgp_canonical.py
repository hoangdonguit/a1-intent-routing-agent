"""Explicit opt-in BGP output compiler. No topology, oracle or routing decisions.

Reparents literal statements of a single IPv4 BGP process into canonical FRR
contexts. This transforms invalid model output; it is NOT raw syntax acceptance.
All input commands except context delimiters must survive exactly, including
wrong ASN/prefix/policy choices. Unknown grammar fails closed.
"""
from collections import Counter
from ipaddress import IPv4Address,IPv4Network
import re

VERSION='single-ipv4-bgp-context-compiler-v1'


class UnsupportedConfig(ValueError):pass


def canonicalize(text):
    global_lines=[];interfaces=[];maps=[];router=[];peers=[];af=[];source=[]
    asn=None;af_seen=0;context=None;current=None
    delimiters={'exit','exit-address-family','end'}
    for number,line in enumerate(text.splitlines(),1):
        statement=line.strip()
        if not statement or statement.startswith(('!','#')):continue
        if '\\n' in statement or '\\r' in statement:raise UnsupportedConfig('Literal escaped newline, not FRR lines')
        if statement in delimiters:context=None;current=None;continue
        words=statement.split();source.append({'line':number,'statement':statement})
        if words[:2]==['router','bgp']:
            if len(words)!=3 or not words[2].isdigit() or asn is not None:raise UnsupportedConfig('Need exactly one numeric BGP process')
            asn=words[2];context='bgp';continue
        if words[:1]==['address-family']:
            if words!=['address-family','ipv4','unicast'] or af_seen:raise UnsupportedConfig('Only one IPv4 unicast AF supported')
            af_seen+=1;context='af';continue
        if words[:1]==['interface']:
            if len(words)!=2:raise UnsupportedConfig('Unknown interface header')
            current=[statement,[]];interfaces.append(current);context='interface';continue
        if words[:1]==['route-map']:
            if len(words)!=4 or words[2] not in ('permit','deny') or not words[3].isdigit():raise UnsupportedConfig('Unknown route-map header')
            current=[statement,[]];maps.append(current);context='map';continue
        if words[:1]==['neighbor']:
            if len(words)<3:raise UnsupportedConfig('Unknown neighbor statement')
            try:IPv4Address(words[1])
            except ValueError as exc:raise UnsupportedConfig('IPv4 direct peers only') from exc
            if len(words)==4 and words[2]=='remote-as' and words[3].isdigit():peers.append(statement)
            elif words[2]=='description' and len(words)>=4:peers.append(statement)
            elif words[2:] == ['activate']:af.append(statement)
            elif len(words)==5 and words[2]=='route-map' and words[4] in ('in','out'):af.append(statement)
            else:raise UnsupportedConfig('Unknown peer option')
            continue
        if words[:1]==['network']:
            if len(words)!=2:raise UnsupportedConfig('Network route-map syntax not supported')
            try:IPv4Network(words[1])
            except ValueError as exc:raise UnsupportedConfig('Invalid network prefix') from exc
            af.append(statement);continue
        if words[:1]==['bgp'] or words[:2]==['no','bgp']:
            accepted=(words[:2] in (['bgp','router-id'],['bgp','log-neighbor-changes'],['bgp','network'],['bgp','ebgp-requires-policy']) or words[:3] in (['no','bgp','network'],['no','bgp','ebgp-requires-policy']))
            if not accepted:raise UnsupportedConfig('Unknown BGP process option')
            router.append(statement);continue
        if context=='interface' and (words[:2]==['ip','address'] or statement=='no shutdown' or words[:1]==['description']):
            current[1].append(statement);continue
        if context=='map' and words[:4]==['match','ip','address','prefix-list'] and len(words)==5:
            current[1].append(statement);continue
        if words[:2] in (['service','integrated-vtysh-config'],['ip','prefix-list'],['ip','route'],['frr','version'],['frr','defaults']) or words[:1]==['hostname']:
            global_lines.append(statement);context=None;current=None;continue
        raise UnsupportedConfig('Unrecognized statement at line '+str(number)+': '+statement)
    if asn is None or af_seen!=1:raise UnsupportedConfig('Missing explicit BGP/IPv4 AF headers')
    output=[*global_lines]
    for header,children in interfaces:output += [header,*[' '+s for s in children],'exit']
    for header,children in maps:output += [header,*[' '+s for s in children],'exit']
    output += ['router bgp '+asn,*[' '+s for s in router],*[' '+s for s in peers],
               ' address-family ipv4 unicast',*['  '+s for s in af],' exit-address-family','exit']
    original=Counter(x['statement'] for x in source)
    compiled=Counter(s.strip() for s in output if s.strip() not in delimiters)
    if original!=compiled:raise UnsupportedConfig('Compiler changed the literal command multiset')
    return '\n'.join(output)+'\n',{'version':VERSION,'source_statements':source,'command_multiset_preserved':True,
              'scope':'Context/order transform only; raw output remains separately failed/valid. Same compiler must be shared by every compared method.'}
