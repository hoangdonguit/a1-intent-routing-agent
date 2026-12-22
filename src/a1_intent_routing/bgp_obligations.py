"""Opt-in offline readiness ledger, not a replacement for acceptance/grader.

Missing IN attachments are experimental diagnostic-completion obligations.
OUT policy assertions follow the existing grader's declared-origin scope;
all fourteen sender advertisement checks remain mandatory in the real lab.
Nonconnected origins block calibrated coverage, never become FRR syntax errors.
"""
from copy import deepcopy
from ipaddress import IPv4Interface
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import hashlib
from .bgp_object_transaction import render
from .bgp_origin_coverage import origination_gaps
from .bgp_policy_trace import export_witnesses
from .bgp_public_precheck import policy_action,audit,PROFILE
from .policy import check_protocols
VERSION='bgp-offline-obligation-ledger-v1'

def check(plan,public,topology,base,config_dir=None):
    configs=render(plan,base)
    if config_dir is None:
        with TemporaryDirectory() as directory:
            for n,text in configs.items():Path(directory,n+'.conf').write_text(text)
            return _check(plan,public,topology,configs,Path(directory))
    folder=Path(config_dir);folder.mkdir(parents=True,exist_ok=True)
    for n,text in configs.items():(folder/(n+'.conf')).write_text(text)
    return _check(plan,public,topology,configs,folder)

def _check(plan,public,topology,configs,folder):
    nodes={n.name:n for n in topology.nodes};devices={n['id']:n for n in plan['devices']};spec=public['specification']['bgp']
    policies={p['id']:p for p in plan['policies']};rows=[];bindings=[]
    def add(ident,family,state,**kw):rows.append({'id':ident,'family':family,'state':state,**kw})
    host_prefix={h:str(IPv4Interface(nodes[h].interfaces[0].ipv4).network) for h in spec['advertise_hosts']}
    banned={host_prefix[h] for h in spec['deny_export_hosts']};allowed=set(host_prefix.values())-banned
    for link in topology.links:
        for a,b in ((link.a,link.b),(link.b,link.a)):
            if nodes[a.node].kind!='router' or nodes[b.node].kind!='router' or spec['asns'][a.node]==spec['asns'][b.node]:continue
            ip=str(topology.interfaces[b].ip);node=devices[a.node];peer=next((p for p in node['peers'] if p['address']==ip),None)
            key=a.node+':'+ip
            attached=peer is not None and peer['ipv4'] and peer['import']!='none'
            add('IN:'+key+':in','IN','resolved' if attached else 'open',router_applying=a.node,peer_router=b.node,peer_ip=ip,peer_id=peer['id'] if peer else None,direction='in',route_direction=b.node+' -> '+a.node,
                observed_binding=peer['import'] if peer else None,requirement='diagnostic completion of missing IN attachment; not independently a per-peer intent assertion',policy=deepcopy(policies.get(peer['import'])) if attached else None)
            if peer is None:continue
            bindings.append({'router':a.node,'peer_router':b.node,'peer_id':peer['id'],'ip':ip,'in':peer['import'],'out':peer['export']})
            witnesses=export_witnesses(configs[a.node],list(banned))
            for prefix in sorted(banned):
                trace=next((w for w in witnesses if w['peer']==ip and w['prefix']==prefix),None)
                action='deny' if peer['export']=='none' else trace['candidate_export_decision'] if trace and not trace['unavailable'] else None
                declared_origin=prefix in node['originate']
                state='coverage_blocked' if action is None else ('resolved' if action=='deny' else 'open') if declared_origin else 'diagnostic_only'
                add('OUT:'+key+':out:'+prefix,'OUT',state,router_applying=a.node,peer_router=b.node,peer_ip=ip,peer_id=peer['id'],direction='out',prefix=prefix,policy_id=peer['export'],observed=action,
                    required_policy_assertion=declared_origin,expected='deny' if declared_origin else 'valid mapped OUT probe; DENY not independently required by current grader for nonorigin',
                    native_advertisement_assertion='absence required for every eBGP direction; pending lab',trace=trace)
    gaps=origination_gaps(topology,{n:folder/(n+'.conf') for n in configs})
    for gap in gaps:add('ORIGIN:'+gap['device']+':'+str(gap['prefix']),'ORIGINATION','coverage_blocked',**gap,meaning='Outside current calibrated coverage, not invalid FRR. Renderer never removes or relocates it.')
    for host in spec['deny_export_hosts']:
        source=next(b.node if a.node==host else a.node for link in topology.links for a,b in [(link.a,link.b)] if host in (a.node,b.node))
        prefix=host_prefix[host];present=prefix in devices[source]['originate']
        add('KEEP_SOURCE:'+source+':'+prefix,'KEEP','resolved' if present else 'open',device=source,prefix=prefix,expected='source network present under current network-only IR; main connected/BGP presence still requires actual tools',observed=present)
    # A policy-transfer graph is only a necessary condition, not reachability proof.
    for prefix in sorted(allowed):
        connected_sources={n for n in devices if prefix in devices[n]['originate'] and prefix in {str(IPv4Interface(i.ipv4).network) for i in nodes[n].interfaces}}
        reached=set(connected_sources)
        changed=True
        while changed:
            changed=False
            for edge in bindings:
                sender=devices[edge['router']];receiver=devices[edge['peer_router']]
                left=next(p for p in sender['peers'] if p['address']==edge['ip'])
                local=str(next(topology.interfaces[a].ip for link in topology.links for a,b in ((link.a,link.b),(link.b,link.a)) if a.node==edge['router'] and b.node==edge['peer_router']))
                right=next((p for p in receiver['peers'] if p['address']==local),None)
                if sender['id'] in reached and left['ipv4'] and right and right['ipv4'] and policy_action(plan,left['export'],prefix)=='permit' and policy_action(plan,right['import'],prefix)=='permit' and receiver['id'] not in reached:
                    reached.add(receiver['id']);changed=True
        for node in sorted(devices):
            add('KEEP_TRANSFER:'+node+':'+prefix,'KEEP','resolved' if node in reached else 'open',device=node,prefix=prefix,expected='necessary policy-permitted path for public allowed LAN; not proof of BGP/FIB/traffic',observed=node in reached)
    precheck=audit(plan,public,topology,profile=PROFILE)
    protocol=check_protocols(topology,{n:folder/(n+'.conf') for n in configs},['bgp'],fixed_asns=spec['asns'])
    blockers=[r['id'] for r in rows if r['state'] in ('open','coverage_blocked')]
    ready=not blockers and precheck['status']=='pass' and protocol['status']=='pass'
    return {'version':VERSION,'scope':'necessary offline checks and diagnostic-completion gate;not acceptance/full pass','rows':rows,'blockers':blockers,'offline_ready':ready,
        'counts':{f:dict(Counter(r['state'] for r in rows if r['family']==f)) for f in ('IN','OUT','ORIGINATION','KEEP')},
        'public_precheck':precheck,'protocol_scope':protocol,'shared_policy_bindings':[{'policy_id':ident,'policy':deepcopy(value),'references':[{'router':p['router'],'peer_id':p['peer_id'],'peer_ip':p['ip'],'direction':direction} for p in bindings for direction in ('in','out') if p[direction]==ident]} for ident,value in policies.items()],
        'config_sha256':{n:hashlib.sha256(t.encode()).hexdigest() for n,t in configs.items()},'pending':['real FRR syntax/load','actual convergence/RIB/next-hop/traffic','all14 native sender advertisement checks','full Batfish and pre/post admission']}

def compare(before,after,patch,parent,candidate):
    previous={r['id']:r for r in before['rows']};current={r['id']:r for r in after['rows']};delta=[]
    for ident,old in previous.items():
        if old['state'] not in ('open','coverage_blocked'):continue
        new=current.get(ident)
        delta.append({'id':ident,'family':old['family'],'before':old['state'],'after':new['state'] if new else 'resolved_by_absence' if old['family']=='ORIGINATION' else 'missing_evidence'})
    old_nodes={n['id']:n for n in parent['devices']};new_nodes={n['id']:n for n in candidate['devices']};notes=[]
    for i,action in enumerate(patch['actions']):
        if action['op']!='set_originate':continue
        node=action['device_id']
        unresolved=[r['id'] for r in after['rows'] if r['family']=='ORIGINATION' and r.get('device')==node and r['state']=='coverage_blocked']
        if old_nodes[node]['originate']==new_nodes[node]['originate'] and unresolved:notes.append({'action_index':i,'device':node,'reason':'unchanged_value_leaves_coverage_obligations_open','obligations':unresolved})
    return {'obligation_delta':delta,'unhelpful_unchanged_actions':notes,'new_blockers':[r for r in after['blockers'] if r not in before['blockers']]}

def compact_feedback(parent_ledger,replay_ledger):
    return {'parent_obligations':{
        'IN_missing':[{'at':r['router_applying'],'peer':r['peer_id'],'peer_ip':r['peer_ip'],'route_from':r['peer_router'],'direction':'in'} for r in parent_ledger['rows'] if r['family']=='IN' and r['state']=='open'],
        'OUT_shared_groups':[{'id':p['policy_id'],'references':p['references']} for p in parent_ledger['shared_policy_bindings'] if any(r['family']=='OUT' and r['state']=='open' and r['policy_id']==p['policy_id'] for r in parent_ledger['rows'])],
        'OUT_requirement':'No H2 advertisements on all14 directions; required policy assertions DENY at every declared origin. Keep allowed H1/H3 transfer.',
        'outside_origin_coverage':[{'router':r['device'],'prefix':r['prefix']} for r in parent_ledger['rows'] if r['family']=='ORIGINATION'],
        'keep':'H2 at its public source; H1<->H3 and remote allowed LANs via BGP; interfaces/ASNs/peering unchanged.'},
        'last_rejected_patch_replay':{'remaining_IN':[{'at':r['router_applying'],'from':r['peer_router'],'peer':r['peer_id']} for r in replay_ledger['rows'] if r['family']=='IN' and r['state']=='open'],'remaining_OUT':sum(r['family']=='OUT' and r['state']=='open' for r in replay_ledger['rows']),'remaining_origin_coverage':sum(r['family']=='ORIGINATION' for r in replay_ledger['rows'])},
        'contract':'This request starts from original parent, NOT last rejected candidate. atomic-v2 has no put_policy: a shared definition is changed through explicit peer policy decisions/bindings for every affected peer (set_peer_policy or put_peer); unchanged bindings keep old policy. Use one put_peer when replacing both directions, never overlap child writes. All replacement values remain your choices. Nonconnected origins are coverage gaps, not missing-prefix requests or automatically invalid FRR.'}
