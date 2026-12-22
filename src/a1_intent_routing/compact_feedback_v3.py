"""Coverage observations describe existing statements, never missing origins."""
import json
from .compact_feedback import payload as previous, compact

VERSION='compact-existing-origin-feedback-v3'


def payload(initial, method, plan, result, topology):
    request=previous(initial,method,plan,result,topology)
    if method!='A2':
        return request
    value=json.loads(request['messages'][-1]['content']);value['version']=VERSION
    coverage=value.get('coverage')
    if coverage:
        coverage['existing_unsupported_origin_statements']=[
            dict(row,currently_configured=True,not_a_missing_prefix=True) for row in coverage.pop('gaps')]
        coverage['meaning']=('These network statements ALREADY EXIST in current_plan. '
            'The pinned Batfish model has uncalibrated behavior for these nonconnected origins. '
            'Adding the same prefix again is a duplicate, not a repair. '
            'No particular edit is prescribed: choose decisions preserving all public intent requirements. '
            'Coverage is not a proof that native FRR configuration is invalid.')
    # Prefer independently measured sender-policy violations over downstream route failures.
    exporter=next((r for r in result.get('reports',[]) if r.get('tool')=='bgp_export_tester'),{})
    roots=[]
    for error in exporter.get('errors',[]):
        if error.get('status')!='fail' or not error.get('property','').startswith('export_policy:'):
            continue
        _,address,prefix=error['property'].split(':',2)
        node=next((d for d in plan['devices'] if d['id']==error.get('device')),None)
        peer=next((p for p in node['peers'] if p['address']==address),None) if node else None
        if peer is None:
            continue
        roots.append({'tool':'bgp_export_tester','property':error['property'],
            'location':{'device_id':node['id'],'peer_id':peer['id'],'direction':'export','policy_id':peer['export']},
            'prefix':prefix,'expected':compact(error.get('expected')),'observed':compact(error.get('observed'))})
        if len(roots)==3:
            break
    if roots:
        value['root_findings']=roots
        value['finding_selection']='first3 directly observed sender-policy failures; downstream failures retained locally'
    value['transaction_semantics']='Return a full plan or literal edits. add_origin_prefix adds only an absent prefix; remove_origin_prefix removes only a present prefix. Duplicate additions are rejected, never converted into removals.'
    request['messages'][-1]['content']=json.dumps(value,ensure_ascii=False,separators=(',',':'))
    return request
