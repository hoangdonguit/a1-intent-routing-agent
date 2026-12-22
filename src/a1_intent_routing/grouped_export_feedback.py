"""All observed export failures grouped by prefix, with actual peer bindings."""
import json
from .compact_feedback_v3 import payload as previous

VERSION='all-observed-export-bindings-v4'


def payload(initial,method,plan,result,topology):
    request=previous(initial,method,plan,result,topology)
    if method!='A2':return request
    value=json.loads(request['messages'][-1]['content']);value['version']=VERSION
    report=next((r for r in result.get('reports',[]) if r.get('tool')=='bgp_export_tester'),{})
    checks=report.get('checks',[]);groups={};bindings=[];policies={p['id']:p for p in plan['policies']}
    for check in checks:
        prop=check.get('property','')
        if not prop.startswith('export_policy:'):continue
        _,address,prefix=prop.split(':',2)
        node=next((d for d in plan['devices'] if d['id']==check['device']),None)
        peer=next((p for p in node['peers'] if p['address']==address),None) if node else None
        if peer is None:raise ValueError('Measured export peer cannot be bound to current plan')
        policy=policies.get(peer['export'])
        location={'device_id':node['id'],'peer_id':peer['id'],'peer_address':address,
                  'direction':'export','policy_id':peer['export']}
        advertised=next((c for c in checks if c.get('device')==node['id'] and
            c.get('property')=='advertised:'+address+':'+prefix),None)
        row=dict(location,expected=check['expected'],observed=check['observed'],
                 measured_status=check['status'],current_policy_default=policy['default'] if policy else None)
        if advertised:row['native_advertised_observation']=advertised['observed']
        bindings.append(row)
        if check['status']=='fail':groups.setdefault(prefix,[]).append(row)
    value['root_findings']=[{'tool':'bgp_export_tester','property':'export_policy',
        'prefix':prefix,'all_failed_bound_peers':peers} for prefix,peers in sorted(groups.items())]
    value['all_measured_export_bindings']=bindings
    value['finding_selection']='all mapped export_policy checks and all failed peers retained, not a prefix of3errors; native receiver RIB is not export evidence'
    value['repair_goals']='Address all listed tool findings while preserving public intent. A policy default deny can affect prefixes not mentioned in its explicit rules; evaluate the complete current policy against required public behavior. Coverage observations concern already-configured statements. The client does not infer or change network decisions.'
    request['messages'][-1]['content']=json.dumps(value,ensure_ascii=False,separators=(',',':'))
    return request
