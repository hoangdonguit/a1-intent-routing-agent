"""Feedback from actual mapped policy queries, not a synthesized repair plan."""
import json
from .compact_feedback_v3 import payload as previous
VERSION='measured-required-prefix-policy-cut-v5'


def payload(initial,method,plan,result,topology,probe):
    request=previous(initial,method,plan,result,topology)
    if method!='A2':return request
    value=json.loads(request['messages'][-1]['content']);value['version']=VERSION
    bindings={};peers={(d['id'],p['id']):p for d in plan['devices'] for p in d['peers']}
    for row in probe['rows']:
        key=(row['device_id'],row['peer_id'])
        if key not in peers or peers[key]['export']!=row['policy_id']:
            raise ValueError('Policy measurement/source binding mismatch')
        target=bindings.setdefault(key,{'device_id':key[0],'peer_id':key[1],
            'policy_id':row['policy_id'],'tested_prefix_actions':{}})
        target['tested_prefix_actions'][row['prefix']]=row['action']
    value['current_mapped_policy_measurement']={'tool':probe['tool'],'scope':probe['scope'],
        'bindings':list(bindings.values()),'prefixes':probe['prefixes']}
    value['root_findings']=[{'tool':probe['tool'],'property':'all_tested_export_policies_deny_required_traffic_prefixes',
        'observed':{'denied':sum(r['action']=='DENY' for r in probe['rows']),'tested':len(probe['rows'])},
        'public_requirement':'The original H1→H3 and H3→H1 traffic remains required. Do not infer that every peer must permit every prefix; choose a complete configuration satisfying the public intent.'}]
    value['current_evidence_scope']='These are current offline mapped OUT policy queries, not prior native observations or a full verifier pass. Coverage findings also remain unresolved. Fixing one finding does not waive the others.'
    request['messages'][-1]['content']=json.dumps(value,ensure_ascii=False,separators=(',',':'))
    return request
