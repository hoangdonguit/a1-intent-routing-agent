"""Opt-in single-origin host-LAN representation; model selects every router."""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj,PlanError
VERSION='host-lan-source-choice-v1'
def schema(hosts,routers):return obj({'version':{'enum':[VERSION]},'source_router_for_host_lan':obj({h:{'enum':sorted(routers)} for h in hosts})})
def lower(choice,draft,host_prefix,routers):
    errors=list(Draft202012Validator(schema(host_prefix,routers)).iter_errors(choice))
    if errors:raise PlanError(errors[0].message)
    result=deepcopy(draft);result['originate']={n:[] for n in routers}
    for host,node in choice['source_router_for_host_lan'].items():result['originate'][node].append(host_prefix[host])
    return result
