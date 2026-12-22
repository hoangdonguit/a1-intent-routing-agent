"""Transactional literal edits chosen by a model; no routing decisions or repairs here."""
from copy import deepcopy

EDIT_VERSION='literal-config-edits-v1'


def apply_edits(configs, document):
    if not isinstance(document,dict) or set(document)!={'edits'}:
        raise ValueError('Expected edits object only')
    edits=document['edits']
    if not isinstance(edits,list) or not 1<=len(edits)<=32:
        raise ValueError('Need one to32edits')
    updated=deepcopy(configs)
    for edit in edits:
        if not isinstance(edit,dict) or set(edit)!={'device','find','replace'}:
            raise ValueError('Expected device/find/replace fields only')
        device,find,replacement=(edit[k] for k in ('device','find','replace'))
        if not all(isinstance(x,str) for x in (device,find,replacement)) or device not in configs:
            raise ValueError('Unknown device or non-text edit')
        if not find or len(find)>50000 or len(replacement)>50000:
            raise ValueError('Empty or oversized edit')
        if updated[device].count(find)!=1:
            raise ValueError('Edit must match exactly once in current candidate')
        updated[device]=updated[device].replace(find,replacement,1)
    if updated==configs:raise ValueError('Edits did not change candidate')
    return updated


def edit_schema(devices):
    return {'type':'object','properties':{'edits':{'type':'array','minItems':1,'maxItems':32,'items':{
        'type':'object','properties':{'device':{'type':'string','enum':sorted(devices)},'find':{'type':'string'},'replace':{'type':'string'}},
        'required':['device','find','replace'],'additionalProperties':False}}},'required':['edits'],'additionalProperties':False}
