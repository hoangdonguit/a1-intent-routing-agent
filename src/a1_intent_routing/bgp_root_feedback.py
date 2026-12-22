"""Dev-only bounded feedback covering independent observed failure families."""
from copy import deepcopy
VERSION='bgp-root-family-feedback-v1'
def build(report,parent):
    exports=[];flows=[];coverage=[];convergence=[]
    for tool in report.get('reports',[]):
        for check in tool.get('checks',[]):
            prop=check.get('property','')
            if check['status']=='fail' and tool['tool']=='bgp_export_tester' and prop.startswith('export_policy:'):
                exports.append({k:deepcopy(check[k]) for k in ('device','property','expected','observed') if k in check})
            if check['status']=='fail' and tool['tool']=='lab_ping_tester' and prop.endswith('.reachability'):
                flows.append({k:deepcopy(check[k]) for k in ('device','property_id','expected','observed') if k in check})
            if prop=='bgp_origination_coverage' and check['status']=='environment_error':
                coverage.extend({k:x[k] for k in ('device','prefix','reason') if k in x} for x in check.get('observed',[]))
            if prop=='convergence' and check['status']=='fail':
                neighbors=check.get('observed',{}).get('neighbors',{})
                for node in parent['devices']:
                    for peer in node['peers']:
                        observation=neighbors.get(node['id'],{}).get('peers',{}).get(peer['address'],{})
                        if observation.get('peerState')=='Policy':
                            convergence.append({'device':node['id'],'peer_id':peer['id'],'address':peer['address'],
                                'state':observation.get('state'),'peerState':'Policy','configured_import':peer['import'],'configured_export':peer['export']})
    return {'status':report['status'],'export_policy_failures':exports,'native_traffic_failures':flows,
        'native_policy_state':convergence,'coverage_limits':coverage,
        'coverage_note':'Unsupported origination is not invalid FRR or a missing prefix. Preserve public requirements; do not infer success from absent advertisements on a blocked session.'}
