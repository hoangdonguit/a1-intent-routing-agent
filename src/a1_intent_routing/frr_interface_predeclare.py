"""Opt-in parser projection. Only names already declared later in candidate."""
import re
VERSION='frr-ospf-forward-interface-declarations-v1'


def project(text):
    lines=text.splitlines();declared={};refs=[];inside=False
    for index,line in enumerate(lines):
        match=re.fullmatch(r'interface ([A-Za-z0-9_.:-]+)',line)
        if match:declared.setdefault(match[1],index)
        if line=='router ospf':inside=True
        elif line and not line[0].isspace() and line not in ('!','exit'):
            inside=False
        if inside:
            match=re.fullmatch(r'\s+passive-interface ([A-Za-z0-9_.:-]+)',line)
            if match and match[1] not in ('default',):refs.append((match[1],index))
        if line=='exit':inside=False
    names=sorted({name for name,index in refs if name in declared and declared[name]>index})
    prelude=''.join('interface '+name+'\nexit\n' for name in names)
    return prelude+text,{'version':VERSION,'predeclared':names,
        'source':'explicit interface declaration later in candidate; no topology/oracle lookup',
        'addresses_added':False,'routing_decisions_changed':False}
