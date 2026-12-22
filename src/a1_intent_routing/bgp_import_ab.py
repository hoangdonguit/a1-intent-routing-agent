"""Native-only causal diagnostic helpers; never a model repair or grader."""
from copy import deepcopy
from ipaddress import IPv4Network
import re
VERSION='bgp-import-only-ab-v1'
MAP='DIAG_AB_IMPORT_ONLY'
PREFIXES=['192.168.1.0/24','192.168.2.0/24','192.168.3.0/24']

def intervene(configs,peers):
    result=deepcopy(configs);changed=[]
    for node,text in configs.items():
        missing=[p for p in peers if p['sender']==node and p['import_policy']=='none']
        if not missing:continue
        if MAP in text:raise ValueError('Diagnostic map collision')
        for p in missing:
            if re.search(r'^\s*neighbor\s+'+re.escape(p['peer_ip'])+r'\s+route-map\s+\S+\s+in\s*$',text,re.M):raise ValueError('IR/config IN binding conflict')
        needle=' address-family ipv4 unicast\n'
        if text.count(needle)!=1 or text.count('router bgp ')!=1:raise ValueError('Unrecognized FRR AF layout')
        additions=''.join('  neighbor '+p['peer_ip']+' route-map '+MAP+' in\n' for p in missing)
        b=text.replace('router bgp ','route-map '+MAP+' permit 10\nexit\nrouter bgp ',1).replace(needle,needle+additions,1)
        # Strong byte check: deleting only diagnostic lines yields the exact A bytes.
        back=b.replace('route-map '+MAP+' permit 10\nexit\n','',1).replace(additions,'',1)
        if back!=text:raise ValueError('Intervention changed unrelated bytes')
        result[node]=b;changed.extend(missing)
    return result,changed

def route_map(raw,advertised=False):
    if not isinstance(raw,dict):raise ValueError('Not a route JSON object')
    keys=['advertisedRoutes'] if advertised else ['routes','receivedRoutes']
    key=next((k for k in keys if isinstance(raw.get(k),dict)),None)
    if key is None:raise ValueError('Unrecognized per-peer route JSON, empty object is not evidence')
    for prefix in raw[key]:IPv4Network(prefix,strict=True)
    if advertised and (type(raw.get('totalPrefixCounter')) is not int or raw['totalPrefixCounter']<len(raw[key])):raise ValueError('Invalid advertised counters')
    if not advertised and not any(k in raw for k in ('totalPrefixCounter','totalRoutes','bgpTableVersion','tableVersion','bgpLocalRouterId','routerId')):raise ValueError('Missing accepted-route metadata')
    return raw[key]

def conclusion(a,b):
    if not a.get('quality') or not b.get('quality'):return 'insufficient_peer_evidence'
    if a['sent'] and b['sent'] and not a['accepted'] and b['accepted']:return 'same_prefix_sent_both_receiver_accepts_only_B'
    if not a['sent'] or not b['sent']:return 'blocked_before_IN_effect_not_identified'
    if a['accepted'] and b['accepted']:return 'accepted_both_no_missing_IN_effect_shown'
    if not b['accepted']:return 'sent_but_still_not_accepted_in_B'
    return 'not_identified'

def check_id(c):return c.get('property_id') or (str(c.get('device'))+':'+c['property'])
