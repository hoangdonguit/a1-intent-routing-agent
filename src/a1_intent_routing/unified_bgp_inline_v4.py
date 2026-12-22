"""Inline v4: explicit larger output allowance and located import blockers.
Renderer/schema/prompt remain v3; model decisions are never corrected here.
"""
from copy import deepcopy
import json
from . import unified_bgp_v2 as previous
from . import unified_bgp_inline as codec
VERSION='unified-public-bgp-inline-v4'
WIRE_VERSION=codec.WIRE_VERSION
MODEL,MODEL_DIGEST=codec.MODEL,codec.MODEL_DIGEST
OPTIONS=deepcopy(codec.OPTIONS)
OPTIONS['num_predict']=4096
schema,lower,view,materialize,validation_errors=codec.schema,codec.lower,codec.view,codec.materialize,codec.validation_errors
stop=codec.stop

def initial(root,cid,settings):
    return codec.initial(root,cid,settings)


def feedback_groups(result,plan):
    groups=[]
    for finding in previous.feedback_groups(result,plan):
        prop=finding.get('property','')
        if plan and prop.startswith('all_local_imports_blocked:'):
            prefix=prop.split(':',1)[1];locations=[]
            policies={p['id']:p for p in plan['policies']}
            for i,node in enumerate(plan['devices']):
                if node['id']!=finding.get('device'):continue
                for j,peer in enumerate(node['peers']):
                    if not peer['ipv4']:continue
                    policy=policies[peer['import']]
                    match=next(((k,r) for k,r in enumerate(policy['rules']) if r['prefix']==prefix),None)
                    index,rule=match if match is not None else (None,None)
                    action=rule['action'] if rule else policy['default']
                    if action!='deny':continue
                    field='rules.'+str(index)+'.action' if rule else 'default'
                    locations.append({'device':node['id'],'peer_id':peer['id'],'peer_address':peer['address'],
                        'direction':'import','path':f'$.devices.{i}.peers.{j}.import_policy.'+field,
                        'prefix':prefix,'observed_action':action,'match':'first exact rule' if rule else 'default'})
            finding=dict(finding,locations=locations)
        groups.append(finding)
    # Show a localized root before less actionable cascaded route observations.
    return sorted(groups,key=lambda g:0 if g.get('locations') else 1)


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
    groups=feedback_groups(result,plan)
    if not groups:raise ValueError('No structured evidence')
    for count in range(min(8,len(groups)),0,-1):
        request['messages'][-1]['content']=json.dumps({'status':result['status'],'findings':groups[:count]},ensure_ascii=False,separators=(',',':'))
        measured=guard.measure(request)
        if measured['within_budget']:return request,measured
    raise ValueError('A2 context overflow')
