"""Model-selected source relation, inverted literally into whole router lists.

No topology/intent is consulted during lowering. Unselected routers receive
no origins for that prefix because this is an explicit complete relation.
"""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj,PlanError
VERSION='bgp-prefix-source-relation-v1'
def schema(prefixes,routers):
    return obj({'version':{'enum':[VERSION]},'sources_by_prefix':obj({p:{'type':'array','maxItems':len(routers),'uniqueItems':True,'items':{'enum':sorted(routers)}} for p in sorted(prefixes)})})
def lower(decision,draft,prefixes,routers):
    errors=list(Draft202012Validator(schema(prefixes,routers)).iter_errors(decision))
    if errors:raise PlanError(errors[0].message)
    result=deepcopy(draft);result['originate']={node:[] for node in sorted(routers)}
    for prefix,selected in decision['sources_by_prefix'].items():
        for node in selected:result['originate'][node].append(prefix)
    return result
