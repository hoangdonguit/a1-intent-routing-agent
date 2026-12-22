"""Offline evidence audit. Preserve original unknown-quality AB outputs.

Neighbor-detail command failed. Causal rows use independently validated
running config, Established summaries, sender advertisements, receiver routes
from that exact peer and prefix path provenance. Not a grader change.
"""
import sys,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_import_ab as original
from a1_intent_routing import bgp_import_ab as helper
from a1_intent_routing.verifiers import parse_bgp_summary
OUT=ROOT/'results/bgp-import-ab-20261207'
read=original.r.read

def verified_command(item,node,query,text=False):
    raw=read(Path(item['file']));expected=['docker','exec','clab-a1-sixrouter-'+node,'vtysh','-c',query]
    if raw.get('argv')!=expected or raw.get('returncode')!=0:raise ValueError('Unsuccessful or wrong scoped command: '+item['file'])
    if not isinstance(raw.get('stdout'),str):raise ValueError('Missing raw stdout')
    if text:
        if raw['stdout']!=item['text'] or 'Current configuration:' not in raw['stdout']:raise ValueError('Unrecognized running config')
        return raw['stdout']
    parsed=json.loads(raw['stdout'])
    if parsed!=item.get('raw') or not isinstance(parsed,dict) or not parsed:raise ValueError('Unrecognized JSON or observation/raw mismatch')
    return parsed

def path_peer(path):return path.get('peer',{}).get('peerId') or path.get('peerId')

def observation(data,peer,prefix,variant):
    sender=peer['sender'];receiver=peer['receiver'];ip=peer['peer_ip'];local=peer['local_ip']
    send=next(p for p in data['peers'] if p['sender']==sender and p['receiver']==receiver)
    recv=next(p for p in data['peers'] if p['sender']==receiver and p['receiver']==sender)
    sr=data['routers'][sender];rr=data['routers'][receiver]
    result={'usable_route_evidence':False,'neighbor_detail':'unavailable_unknown_command','sent':None,'accepted':None}
    try:
        sent=verified_command(send['advertised'],sender,'show bgp ipv4 unicast neighbors '+ip+' advertised-routes json')
        received=verified_command(recv['accepted'],receiver,'show bgp ipv4 unicast neighbors '+local+' routes json')
        prefixes=helper.route_map(sent,True);accepted=helper.route_map(received)
        ss=parse_bgp_summary(verified_command(sr['summary'],sender,'show bgp ipv4 unicast summary json'))
        rs=parse_bgp_summary(verified_command(rr['summary'],receiver,'show bgp ipv4 unicast summary json'))
        if ss['peers'].get(ip,{}).get('state')!='Established' or rs['peers'].get(local,{}).get('state')!='Established':raise ValueError('Peer not Established')
        running=verified_command(rr['running_config'],receiver,'show running-config',True)
        sender_running=verified_command(sr['running_config'],sender,'show running-config',True)
        in_maps=re.findall(r'^\s*neighbor\s+'+re.escape(local)+r'\s+route-map\s+(\S+)\s+in\s*$',running,re.M)
        if in_maps!=([] if variant=='A' else [helper.MAP]):raise ValueError('IN intervention not verified')
        receiver_rib=verified_command(rr['bgp_rib'],receiver,'show bgp ipv4 unicast json')
        main=verified_command(rr['main_rib'],receiver,'show ip route json')
        detail=verified_command(rr['prefix_detail'][prefix],receiver,'show bgp ipv4 unicast '+prefix+' json')
        if detail.get('prefix')!=prefix or not isinstance(detail.get('paths'),list):raise ValueError('Prefix detail shape unknown')
        sender_rib=verified_command(sr['bgp_rib'],sender,'show bgp ipv4 unicast json')
        source_paths=sender_rib.get('routes',{}).get(prefix,[])
        paths=detail['paths'];remote_paths=[p for p in paths if path_peer(p)==local and p.get('valid') is True]
        local_paths=[p for p in paths if p.get('local') is True and p.get('sourced') is True]
        main_rows=main.get(prefix,[])
        result.update(usable_route_evidence=True,sent=prefix in prefixes,accepted=prefix in accepted,receiver_IN=in_maps,
            receiver_peer_state=rs['peers'][local].get('peerState'),sender_OUT=re.findall(r'^\s*neighbor\s+'+re.escape(ip)+r'\s+route-map\s+(\S+)\s+out\s*$',sender_running,re.M),
            valid_received_path_from_this_peer=bool(remote_paths),peer_paths=remote_paths,
            local_paths=local_paths,receiver_bgp_rib=receiver_rib.get('routes',{}).get(prefix,[]),receiver_main_rib=main_rows,
            installed_bgp_route=any(p.get('protocol')=='bgp' and p.get('installed') is True for p in main_rows),
            receiver_declares_network=bool(re.search(r'^\s*network\s+'+re.escape(prefix)+r'\s*$',running,re.M)),
            sender_valid_BGP_path=any(p.get('valid') is True for p in source_paths),
            evidence={'sender_advertised':send['advertised']['file'],'receiver_routes_from_peer':recv['accepted']['file'],
                'sender_summary':sr['summary']['file'],'receiver_summary':rr['summary']['file'],'sender_running':sr['running_config']['file'],
                'receiver_running':rr['running_config']['file'],'receiver_prefix_paths':rr['prefix_detail'][prefix]['file'],
                'receiver_main_RIB':rr['main_rib']['file'],'sender_BGP_RIB':sr['bgp_rib']['file']})
    except (ValueError,KeyError,TypeError) as exc:result['error']=str(exc)
    return result

def review():
    m=original.check();p=original.OUT;s=read(p/'summary.json');state=read(p/'run-state.json')
    if state['deploys_started']!=2 or s['restore']['status']!='pass':raise RuntimeError('AB not fully completed/restored')
    observations={v:read(p/v/'peer-observations.json') for v in ('A','B')};rows=[]
    for peer in m['peers']:
        for prefix in helper.PREFIXES:
            data={v:observation(observations[v],peer,prefix,v) for v in ('A','B')};a,b=data['A'],data['B'];finding='insufficient_route_evidence'
            if a['usable_route_evidence'] and b['usable_route_evidence']:
                if a['sent'] and b['sent'] and not a['accepted'] and b['accepted'] and b['valid_received_path_from_this_peer']:finding='same_prefix_sent_both_valid_peer_route_only_B'
                elif not a['sent'] or not b['sent']:finding='sender_did_not_advertise_in_one_arm_IN_effect_not_identified'
                elif a['accepted'] and b['accepted']:finding='accepted_both'
                else:finding='no_direct_IN_effect_identified'
            rows.append({'sender':peer['sender'],'receiver':peer['receiver'],'prefix':prefix,'finding':finding,'A':a,'B':b})
    failures=[]
    for va in s['native_assertions']:
        failures.append({'variant':va['variant'],'native_status':va['native_status'],'restored_baseline_ids':[v['id'] for v in va['baseline13'] if v['status']=='pass'],'remaining_failures':va['all_failed_ids']})
    h2_rows=[r for r in rows if r['prefix']==helper.PREFIXES[1]]
    h2_valid=sum(r['B']['usable_route_evidence'] for r in h2_rows)
    h2_leaks=[r for r in h2_rows if r['B']['sent'] is True]
    raw_files=[f for v in ('A','B') for f in (p/v/'peer-evidence').glob('*-command.json')]
    raw_files += [p/v/'native-report.json' for v in ('A','B')]+[p/'config.diff',p/'summary.json',p/'run-state.json']
    result={'version':'bgp-import-ab-offline-route-audit-v1','scope':'native causal AB;not model repair or full acceptance','deploys':2,'model_calls':0,
        'native':failures,'peer_prefix_rows':rows,'direct_causal_rows':sum(r['finding']=='same_prefix_sent_both_valid_peer_route_only_B' for r in rows),
        'H2_B_directions_validated':h2_valid,'H2_B_export_violations':len(h2_leaks),
        'neighbor_detail_gap':'All 28 neighbor-detail commands rejected by pinned FRR. Original summary/table kept unchanged; independent raw routes/summary/running/prefix paths audited here. No claim of complete neighbor-detail capture.',
        'Batfish':s['Batfish'],'restore':s['restore'],'original_table_retained':str(p/'peer-prefix-table.json'),
        'files_sha256':{str(f):original.r.sha(f) for f in raw_files}}
    OUT.mkdir(exist_ok=True);original.r.save(OUT/'completed.json',result)
    lines=['| Peer | Prefix | A sent/accepted | B sent/accepted | Valid B route from peer | Finding |','|---|---|---|---|---|---|']
    for row in rows:
        def cell(v):
            x=row[v];return str(int(x['sent']))+'/'+str(int(x['accepted'])) if x['usable_route_evidence'] else '?'
        lines.append('| '+row['sender']+' → '+row['receiver']+' | '+row['prefix']+' | '+cell('A')+' | '+cell('B')+' | '+str(row['B'].get('valid_received_path_from_this_peer'))+' | '+row['finding']+' |')
    (OUT/'peer-prefix-audited.md').write_text('\n'.join(lines)+'\n')
    print('Direct causal rows',result['direct_causal_rows'],'H2valid',h2_valid,'leaks',len(h2_leaks),'report',OUT/'completed.json')
if __name__=='__main__':review()
