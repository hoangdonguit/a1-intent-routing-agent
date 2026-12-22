"""Experimental patch admission, not a replacement for the full BGP grader.

Property identity includes tool, case/spec scope, device, explicit property ID
and expectation. Evidence must be present and sender observations must actually
come from an Established session and a recognized advertised-routes response.
"""
from copy import deepcopy
from pathlib import Path
from ipaddress import IPv4Interface
import hashlib,json
from .bgp_plan import digest,PlanError
from . import bgp_object_transaction as atomic
from .bgp_export import advertised_prefixes,bgp_prefixes
from .verifiers import parse_bgp_summary
VERSION='bgp-patch-admission-prepost-v1'
TOOLS={'syntax_checker','protocol_scope','lab_ping_tester','batfish_verifier','bgp_export_tester'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def ir_hash(ir):return digest(ir)  # sorted dictionary keys; list/rule order stays intact


def property_key(scope,tool,check):
    return digest([scope,tool,check.get('device'),check.get('property_id',check['property']),
                   check['property'],check.get('expected')])


def _evidence(check):
    files=check.get('evidence',[])
    if not files or any(not Path(p).is_file() for p in files):return None
    return {str(p):sha(p) for p in files}


def _sender_quality(check):
    _,peer,prefix=check['property'].split(':',2);node=check['device'];session=False;ad=None
    for filename in check.get('evidence',[]):
        value=read(filename);argv=value.get('argv',[]);command=' '.join(argv)
        if value.get('returncode')!=0 or 'clab-a1-sixrouter-'+node not in argv:continue
        if 'show bgp ipv4 unicast summary json' in command:
            state=parse_bgp_summary(json.loads(value['stdout']))['peers'].get(peer,{})
            session=state.get('state')=='Established'
        if 'show bgp ipv4 unicast neighbors '+peer+' advertised-routes json' in command:
            prefixes=advertised_prefixes(json.loads(value['stdout']));ad=prefix in prefixes
    observed=check.get('observed',{})
    return session and ad is not None and isinstance(observed,dict) and observed.get('advertised') is ad


def _source_observations(result_path,topology,public):
    lab=Path(result_path).parent/'lab';export=Path(result_path).parent/'export';checks=[]
    nodes={n.name:n for n in topology.nodes}
    for host in public['specification']['bgp'].get('deny_export_hosts',[]):
        prefix=str(IPv4Interface(nodes[host].interfaces[0].ipv4).network)
        source=next((b.node if a.node==host else a.node for link in topology.links for a,b in [(link.a,link.b)] if host in (a.node,b.node)),None)
        for prop,folder,query in [('source_main_rib',lab,'show ip route json'),('source_bgp_rib',export,'show bgp ipv4 unicast json')]:
            candidates=[]
            for p in folder.glob('*-command.json'):
                v=read(p)
                if v.get('returncode')==0 and 'clab-a1-sixrouter-'+str(source) in v.get('argv',[]) and query in v.get('argv',[]):candidates.append((p,v))
            observed=None;evidence=[]
            if candidates:
                p,v=sorted(candidates,key=lambda x:x[0].name)[-1];evidence=[str(p)]
                try:
                    raw=json.loads(v['stdout'])
                    if prop=='source_main_rib':observed=any(r.get('protocol')=='connected' and r.get('selected') is True for r in raw.get(prefix,[]))
                    else:observed=prefix in bgp_prefixes(raw)
                except (ValueError,KeyError,TypeError):pass
            checks.append({'device':source,'property':prop+':'+prefix,'property_id':str(source)+':'+prop+':'+prefix,
                'expected':{'node':source,'prefix':prefix,'present':True,'rib':'FRR main/connected' if prop=='source_main_rib' else 'FRR BGP'},
                'observed':observed,'status':'environment_error' if observed is None else 'pass' if observed else 'fail','evidence':evidence})
    return checks


def snapshot(result_path,ir,configs,topology,public,scope,base):
    from .bgp_inline_compiler_v3 import render
    result=read(result_path);configs=Path(configs)
    if render(ir,base)!={p.stem:p.read_text() for p in configs.glob('*.conf')}:raise ValueError('IR/config byte binding mismatch')
    reports=result.get('reports',[]);observations={};files={str(Path(result_path)):sha(result_path)};blocked=[]
    for report in reports+[{'tool':'source_rib_observer','checks':_source_observations(result_path,topology,public)}]:
        tool=report['tool']
        for check in report.get('checks',[]):
            if check['property'].startswith('policy_probe:'):continue  # explanatory, not mandatory
            key=property_key(scope,tool,check);quality='verified';hashed=_evidence(check)
            if hashed is None:quality='missing_evidence'
            else:files.update(hashed)
            if tool=='batfish_verifier' and report.get('status')=='environment_error':quality='coverage_or_infrastructure'
            if check['status']=='environment_error':quality='unavailable'
            if tool=='bgp_export_tester' and check['property'].startswith('advertised:'):
                try:
                    if not _sender_quality(check):quality='sender_not_established_or_unrecognized'
                except (ValueError,KeyError,TypeError):quality='sender_not_established_or_unrecognized'
            if key in observations:blocked.append('ambiguous_property:'+key)
            observations[key]={'key':key,'tool':tool,**deepcopy(check),'quality':quality}
    present={r['tool'] for r in reports}
    if TOOLS-present:blocked.append('missing_tools:'+','.join(sorted(TOOLS-present)))
    for report in reports:
        if report.get('status')=='environment_error' or report.get('unsupported') or not report.get('checks'):blocked.append('incomplete_report:'+report['tool'])
    if result.get('disagreements'):blocked.append('tool_disagreement')
    for p in configs.glob('*.conf'):files[str(p)]=sha(p)
    return seal({'version':VERSION,'scope':scope,'ir_sha256':ir_hash(ir),'grader_status':result['status'],
        'full_pass':result['status']=='pass' and present==TOOLS and not blocked and all(o['quality']=='verified' and o['status']=='pass' for o in observations.values()),
        'observations':observations,'blocked':blocked,'files':files,'result':str(result_path)})


def seal(value):
    value=deepcopy(value);value.pop('seal',None);value['seal']=ir_hash(value);return value


def verify_snapshot(frame):
    content={k:v for k,v in frame.items() if k!='seal'}
    return frame.get('seal')==ir_hash(content) and all(Path(p).is_file() and sha(p)==h for p,h in frame['files'].items())


def bind(ir,parent_id):return {'parent_id':parent_id,'parent_sha256':ir_hash(ir),'codec':atomic.VERSION,'acceptor':VERSION}


def propose(parent,patch,binding,seen=()):
    if not binding.get('parent_id') or binding.get('codec')!=atomic.VERSION or binding.get('acceptor')!=VERSION:raise PlanError('Invalid runner binding/version')
    if binding['parent_sha256']!=ir_hash(parent):raise PlanError('Stale parent binding')
    candidate=atomic.apply(parent,patch)  # all overlapping writes checked before render
    h=ir_hash(candidate)
    if h==ir_hash(parent):return candidate,{'decision':'reject','reason':'no_op','parent_sha256':h,'candidate_sha256':h}
    if h in seen:return candidate,{'decision':'reject','reason':'cycle','parent_sha256':ir_hash(parent),'candidate_sha256':h}
    return candidate,None


def preserved_keys(parent_frame):
    return sorted(k for k,o in parent_frame['observations'].items() if o['status']=='pass' and o['quality']=='verified')


def decide(parent_frame,candidate_frame,target_keys):
    details={'decision':'reject','promote':False,'target_progress':[],'regressions':[],'insufficient':[],
        'parent_sha256':parent_frame['ir_sha256'],'candidate_sha256':candidate_frame['ir_sha256'],
        'grader_status':candidate_frame['grader_status'],'full_pass':False}
    if parent_frame['scope']!=candidate_frame['scope']:details['reason']='scope_mismatch';return details
    if not verify_snapshot(parent_frame) or not verify_snapshot(candidate_frame):details['reason']='evidence_hash_mismatch';return details
    if parent_frame['ir_sha256']==candidate_frame['ir_sha256']:details['reason']='no_op';return details
    before=parent_frame['observations'];after=candidate_frame['observations']
    for key in preserved_keys(parent_frame):
        a=after.get(key)
        if a is None or a['quality']!='verified':details['insufficient'].append(key)
        elif a['status']!='pass':details['regressions'].append(key)
    for key in target_keys:
        b=before.get(key);a=after.get(key)
        if b is None or b['quality']!='verified' or b['status']!='fail':details['insufficient'].append('invalid_target:'+key);continue
        if a is None or a['quality']!='verified':details['insufficient'].append(key)
        elif a['status']=='pass':details['target_progress'].append(key)
    details['insufficient']+=candidate_frame['blocked']
    # Unknown checks are never converted into positive evidence.
    details['insufficient'] += [k for k,o in after.items() if o['quality']!='verified']
    if details['regressions']:details['reason']='regression'
    elif details['insufficient']:details['reason']='insufficient_evidence'
    elif not details['target_progress']:details['reason']='no_verified_progress'
    else:details.update(decision='accept',promote=True,reason='verified_progress_preserves_preconditions',full_pass=candidate_frame['full_pass'])
    return details


def feedback(frame,targets,branch,rejected=None,control_findings=None):
    observations=frame['observations']
    failures=[observations[k] for k in targets if k in observations and observations[k]['status']=='fail']
    def compact(o):return {k:o[k] for k in ('tool','device','property','property_id','expected','observed') if k in o}
    if branch=='control':
        if control_findings is None:raise ValueError('Control requires frozen current feedback implementation')
        body={'status':frame['grader_status'],'findings':control_findings[:8]}
    else:
        failure=next((o for o in failures if o['device']=='R4'),failures[0] if failures else None)
        positive=next((o for o in observations.values() if o['tool']=='lab_ping_tester' and o.get('property_id')=='traffic:0:reachability' and o['status']=='pass' and o['quality']=='verified'),None)
        if failure is None or positive is None:raise ValueError('Need one verified failure and one verified positive')
        body={'status':frame['grader_status'],'counterexample':compact(failure),'must_preserve':compact(positive),
            'semantics':'Sender advertisement is distinct from receiver RIB; keep original intent and all passed mandatory checks, not only this positive.'}
    if rejected:body['last_rejected_attempt']=rejected
    return body
