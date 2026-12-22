"""Keep historical OUT-target identities using actual mapped probe evidence.

Current grader/report and full_pass flag are unchanged. When an origin is
removed, the same mapped OUT question is emitted as policy_probe rather than
export_policy. Retain its actual DENY/PERMIT as a lineage observation for the
unchanged pre/post guard. Never infer advertisements or waive coverage.
"""
from copy import deepcopy
from pathlib import Path
from . import bgp_patch_acceptance as admission
VERSION='parent-out-target-witness-bridge-v1'

def align(before,after):
    if not admission.verify_snapshot(before) or not admission.verify_snapshot(after):raise ValueError('Snapshot evidence changed')
    result=deepcopy(after);added=[];errors=[]
    if before['scope']!=after['scope']:raise ValueError('Scope mismatch')
    report=admission.read(after['result'])
    bf_ok=any(r['tool']=='batfish_verifier' and r['status']=='pass' for r in report['reports'])
    rows=[c for r in report['reports'] if r['tool']=='bgp_export_tester' for c in r['checks']]
    for key,old in before['observations'].items():
        if key in result['observations'] or old['tool']!='bgp_export_tester' or old['status']!='fail' or not old['property'].startswith('export_policy:'):continue
        try:
            _,peer,prefix=old['property'].split(':',2);node=old['device']
            if old['expected']!='DENY':raise ValueError('Uncalibrated old expectation')
            matched=[r for r in rows if r['device']==node and r['property']=='policy_probe:'+peer+':'+prefix]
            if len(matched)!=1:raise ValueError('Ambiguous/missing successor probe')
            row=matched[0];policy_records=[];binding_records=[];hashes={}
            for filename in row['evidence']:
                value=admission.read(filename);hashes[str(filename)]=admission.sha(filename)
                if isinstance(value,list):binding_records.extend(value)
                elif isinstance(value,dict) and {'binding','direction','input_prefix','rows'}<=set(value):policy_records.append(value)
            if len(policy_records)!=1:raise ValueError('Missing exact policy response')
            value=policy_records[0];binding=value['binding'];raw=value['rows']
            if value['direction']!='out' or value['input_prefix']!=prefix or binding not in binding_records:raise ValueError('Policy query scope mismatch')
            if binding['Node'].lower()!=node.lower() or str(binding['Remote_IP'])!=peer:raise ValueError('Peer binding mismatch')
            policies=binding['Export_Policy']
            valid=isinstance(policies,list) and len(policies)==1 and len(raw)==1 and raw[0].get('Node','').lower()==node.lower() and raw[0].get('Policy_Name')==policies[0] and raw[0].get('Action') in ('DENY','PERMIT')
            if not valid or raw[0]['Action']!=row['observed']:raise ValueError('Unrecognized/mismatched policy action')
            alias=deepcopy(old);alias.update(observed=row['observed'],status='pass' if row['observed']=='DENY' else 'fail',quality='verified' if bf_ok else 'coverage_or_infrastructure',evidence=list(hashes),lineage_source_property=row['property'],lineage_only=True)
            if admission.property_key(after['scope'],'bgp_export_tester',alias)!=key:raise ValueError('Historical target identity mismatch')
            result['observations'][key]=alias;result['files'].update(hashes);added.append(key)
        except (KeyError,ValueError,TypeError,OSError) as exc:
            errors.append({'target':key,'error':str(exc)});result['blocked'].append('parent_out_target_witness_unavailable:'+key)
    result['parent_target_witness_bridge']={'version':VERSION,'original_frame_seal':after['seal'],'added_target_keys':added,'errors':errors,'current_grader_unchanged':True,'full_pass_unchanged':result['full_pass']==after['full_pass']}
    return admission.seal(result)
