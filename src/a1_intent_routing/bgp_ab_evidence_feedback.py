"""Observed A/B facts for model-selected atomic repair; no diagnostic configs."""
from copy import deepcopy
from .bgp_root_feedback import build as root_findings
VERSION='bgp-ab-evidence-atomic-feedback-v1'

def build(report,parent,parent_frame,ab):
    body=root_findings(report,parent)
    causal=[]
    for row in ab['peer_prefix_rows']:
        if row['finding']!='same_prefix_sent_both_valid_peer_route_only_B':continue
        causal.append({'sender':row['sender'],'receiver':row['receiver'],'prefix':row['prefix'],
            'sender_advertised_in_both_arms':True,'A_receiver_accepted_from_sender':row['A']['accepted'],
            'B_receiver_accepted_from_sender':row['B']['accepted'],
            'B_valid_path_peer_ids':[p['peer']['peerId'] for p in row['B']['peer_paths']],
            'B_installed_next_hops':[n['ip'] for route in row['B']['receiver_main_rib'] for n in route.get('nexthops',[]) if n.get('active')],
            'A_local_origin_paths_invalid':any(p.get('local') is True and p.get('valid') is False for p in row['A']['local_paths'])})
    body['causal_diagnostic']={'scope':'Not a model repair and not this parent. Only missing IN bindings were opened on a separate rejected candidate. No diagnostic config is supplied.',
        'observations':causal,'native_A':{'pass':55,'fail':13},'native_B':{'pass':68,'fail':0},
        'H2_sender_directions_observed_B':ab['H2_B_directions_validated'],'H2_export_violations_B':ab['H2_B_export_violations'],
        'limits':'Neighbor detail command unsupported; route provenance independently checked. Batfish not run for B; origination coverage remains open.'}
    body['current_parent_warning']='Repair the current_ir supplied by this runner, not diagnostic B or a rejected candidate. Current parent still has missing imports and export violations shown above. Choose all replacement values yourself.'
    body['verified_parent_preconditions']=[{k:deepcopy(v[k]) for k in ('device','property','expected','observed') if k in v} for v in parent_frame['observations'].values() if v['tool']=='source_rib_observer' and v['status']=='pass' and v['quality']=='verified']
    return body
