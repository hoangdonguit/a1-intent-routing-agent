"""Full public-input BGP synthesis with literal peer-local policies.

Generated IDs are rendering symbols only. No intent, oracle or reference is
available to the lowering function; ordered rules are copied without folding.
"""
from copy import deepcopy
import json
from . import unified_bgp_v2 as previous
from .bgp_plan import obj, digest, PlanError
from .bgp_inline_compiler_v3 import render, validate
VERSION='unified-public-bgp-inline-v3'
WIRE_VERSION='bgp-peer-local-plan-v1'
MODEL,MODEL_DIGEST,OPTIONS=previous.MODEL,previous.MODEL_DIGEST,deepcopy(previous.OPTIONS)
stop=previous.stop


def schema(devices,repair=False):
    full=deepcopy(previous.schema(devices))
    fields=full['properties']['devices']['items']['properties']
    peer=fields['peers']['items']['properties']
    policy=obj({'rules':{'type':'array','maxItems':8,'items':obj({
        'prefix':{'type':'string'},'action':{'enum':['permit','deny']}})},
        'default':{'enum':['permit','deny']}})
    del peer['import'];del peer['export']
    peer['import_policy']=deepcopy(policy);peer['export_policy']=deepcopy(policy)
    fields['peers']['items']['required']=list(peer)
    full['properties'].pop('policies');full['required'].remove('policies')
    full['properties']['version']={'enum':[WIRE_VERSION]}
    return full


def lower(wire,devices):
    from jsonschema import Draft202012Validator
    errors=list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:
        e=errors[0];raise PlanError(e.message,'$.'+'.'.join(map(str,e.path)))
    policies={};nodes=[]
    for source in wire['devices']:
        node={k:deepcopy(source[k]) for k in ('id','asn','originate')};node['peers']=[]
        for item in source['peers']:
            peer={k:deepcopy(item[k]) for k in ('id','address','remote_as','ipv4')}
            for direction in ('import','export'):
                decisions=item[direction+'_policy'];ident='LP'+digest(decisions)[:24]
                policy={'id':ident,'default':decisions['default'],
                    'rules':[dict(r,id='r'+str(i+1)) for i,r in enumerate(decisions['rules'])]}
                if ident in policies and policies[ident]!=policy:raise PlanError('Policy hash collision')
                policies[ident]=policy;peer[direction]=ident
            node['peers'].append(peer)
        nodes.append(node)
    result={'version':'bgp-plan-v1','devices':nodes,'policies':list(policies.values())}
    validate(result,set(devices));return result


def view(plan):
    policies={p['id']:p for p in plan['policies']};nodes=[]
    for source in plan['devices']:
        node={k:deepcopy(source[k]) for k in ('id','asn','originate')};node['peers']=[]
        for item in source['peers']:
            peer={k:deepcopy(item[k]) for k in ('id','address','remote_as','ipv4')}
            for direction in ('import','export'):
                if item[direction] not in policies:raise PlanError('Cannot invent an unattached policy')
                policy=policies[item[direction]]
                peer[direction+'_policy']={'rules':[{k:r[k] for k in ('prefix','action')} for r in policy['rules']], 'default':policy['default']}
            node['peers'].append(peer)
        nodes.append(node)
    return {'version':WIRE_VERSION,'devices':nodes}


def materialize(wire,devices,base,parent=None,repair=False):
    plan=lower(wire,devices);return plan,render(plan,base)


def initial(root,cid,settings):
    from pathlib import Path
    request=previous.initial(root,cid,settings)
    request['messages'][0]['content']=(Path(root)/'prompts/unified-bgp-inline-v3.txt').read_text()
    body=json.loads(request['messages'][1]['content'])
    request['format']=schema(body['base_configs'])
    return request


def validation_errors(exc,wire):
    return [{'tool':'output_validator','property':'output_contract',
             'path':getattr(exc,'path','$'),'observed':str(exc)}]


def repair_request(initial,method,plan,last_text,result,guard,devices,bgp=True):
    if not bgp:return previous.repair_request(initial,method,plan,last_text,result,guard,devices,False)
    if method not in ('A1','A2'):raise ValueError('B1 never receives feedback')
    request=deepcopy(initial)
    own=json.dumps(view(plan),ensure_ascii=False,separators=(',',':')) if plan else last_text
    request['messages'] += [{'role':'assistant','content':own},{'role':'user','content':'FAIL'}]
    if method=='A1':
        measured=guard.measure(request)
        if not measured['within_budget']:raise ValueError('A1 context overflow')
        return request,measured
    # Bound diagnostics retain router/peer/direction. Internal policy IDs are
    # explanatory symbols; full peer-local output never requires referencing one.
    groups=previous.feedback_groups(result,plan)
    if not groups:raise ValueError('No structured evidence')
    for count in range(min(8,len(groups)),0,-1):
        request['messages'][-1]['content']=json.dumps({'status':result['status'],'findings':groups[:count]},ensure_ascii=False,separators=(',',':'))
        measured=guard.measure(request)
        if measured['within_budget']:return request,measured
    raise ValueError('A2 context overflow')
