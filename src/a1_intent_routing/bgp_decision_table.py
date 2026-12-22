"""Complete policy/origination choices lowered literally to atomic-v2.

Peer identity/address/ASN/activation are fixed to the verified parent in this
opt-in repair scope. Required keys prevent omissions, never choose values.
"""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj,PlanError
from . import bgp_object_transaction as atomic
VERSION='bgp-decision-table-v1'

def peer_keys(parent):
    return {node['id']+'__'+peer['id']:(node['id'],peer) for node in parent['devices'] for peer in node['peers']}

def schema(parent):
    policy=obj({'rules':{'type':'array','maxItems':8,'items':obj({'prefix':{'type':'string','pattern':r'^([0-9]{1,3}\.){3}[0-9]{1,3}/([0-9]|[12][0-9]|3[0-2])$'},'action':{'enum':['permit','deny']}})},'default':{'enum':['permit','deny']}})
    return obj({'version':{'enum':[VERSION]},'policies':obj({'p1':deepcopy(policy),'p2':deepcopy(policy)}),
        'originate':obj({n['id']:{'type':'array','maxItems':8,'uniqueItems':True,'items':{'type':'string'}} for n in parent['devices']}),
        'bindings':obj({key:obj({'import':{'enum':['p1','p2']},'export':{'enum':['p1','p2']}}) for key in peer_keys(parent)})})

def lower(parent,decision):
    errors=list(Draft202012Validator(schema(parent)).iter_errors(decision))
    if errors:raise PlanError(errors[0].message,'$.'+'.'.join(map(str,errors[0].path)))
    actions=[{'op':'set_originate','device_id':node['id'],'prefixes':deepcopy(decision['originate'][node['id']])} for node in parent['devices']]
    for key,(node,old) in peer_keys(parent).items():
        refs=decision['bindings'][key]
        peer={k:deepcopy(old[k]) for k in ('id','address','remote_as','ipv4')}
        for direction in ('import','export'):peer[direction+'_policy']=deepcopy(decision['policies'][refs[direction]])
        actions.append({'op':'put_peer','device_id':node,'peer':peer})
    patch={'version':atomic.VERSION,'actions':actions}
    atomic.apply(parent,patch)  # Validate every literal choice and transaction, no repair.
    return patch
