"""Explain unchanged patch targets only when related obligations remain open."""
from .bgp_inline_policy import policy_decisions

def unchanged_open_actions(parent,candidate,patch,ledger):
    before={n['id']:n for n in parent['devices']};after={n['id']:n for n in candidate['devices']}
    old_policies={p['id']:p for p in parent['policies']};new_policies={p['id']:p for p in candidate['policies']};notes=[]
    for index,action in enumerate(patch['actions']):
        node=action['device_id'];op=action['op'];related=[];unchanged=False
        if op=='set_originate':
            unchanged=before[node]['originate']==after[node]['originate']
            related=[r['id'] for r in ledger['rows'] if (r['family']=='ORIGINATION' and r.get('device')==node) or r['id'].startswith('KEEP_SOURCE:'+node+':')]
        elif op in ('put_peer','set_peer_policy'):
            ident=action['peer']['id'] if op=='put_peer' else action['peer_id']
            a=next((p for p in before[node]['peers'] if p['id']==ident),None);b=next((p for p in after[node]['peers'] if p['id']==ident),None)
            if a and b:
                if op=='put_peer':unchanged=a==b
                else:
                    direction=action['direction']
                    unchanged=a[direction]==b[direction] or (a[direction] in old_policies and b[direction] in new_policies and policy_decisions(old_policies[a[direction]])==policy_decisions(new_policies[b[direction]]))
                related=[r['id'] for r in ledger['rows'] if r.get('router_applying')==node and r.get('peer_ip')==b['address'] and (op=='put_peer' or r.get('direction')=={'import':'in','export':'out'}[action['direction']])]
        ids=[r['id'] for r in ledger['rows'] if r['id'] in related and r['state'] in ('open','coverage_blocked')]
        if unchanged and ids:notes.append({'action_index':index,'operation':op,'device':node,'reason':'unchanged_decision_leaves_related_obligations_open','obligations':ids})
    return notes
