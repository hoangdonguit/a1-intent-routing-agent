"""Opt-in bounded observations, not a grader or a network repair solver."""
from copy import deepcopy
import json
from .dev_hybrid import schema

VERSION = 'compact-observed-feedback-v2'


def compact(value, max_items=3):
    if isinstance(value, dict):
        return {k: compact(v, max_items) for k,v in list(value.items())[:8]}
    if isinstance(value, list):
        return [compact(v, max_items) for v in value[:max_items]]
    if isinstance(value, str) and len(value)>400:
        return value[:400]+' [truncated observation; full evidence retained locally]'
    return value


def observations(result, plan, topology):
    reports = {r['tool']:r for r in result.get('reports', [])}
    bf = reports.get('batfish_verifier', {})
    env = [e for r in reports.values() for e in r.get('errors', []) if e.get('status')=='environment_error']
    known = (len(env)==1 and env[0].get('property')=='bgp_origination_coverage'
             and bf.get('status')=='environment_error' and
             len(bf.get('unsupported', []))==1 and
             bf['unsupported'][0].startswith('Transit/nonconnected network origination:'))
    value = {'version':VERSION, 'aggregate_verdict':result['status'], 'root_findings':[]}
    if known:
        # Every gap kept once, without duplicated public topology or tool predictions.
        gaps = env[0]['observed']
        devices = {d['id']:d for d in plan['devices']}
        if not all(g['prefix'] in devices[g['device']]['originate'] for g in gaps):
            raise ValueError('Coverage feedback does not match current plan')
        value['coverage'] = {'property':'bgp_origination_coverage',
            'meaning':'Not invalid FRR. Pinned model uncalibrated for these nonconnected origins. Preserve all public behavior if adapting representation.',
            'gaps':[{'device':g['device'],'prefix':g['prefix']} for g in gaps]}
        from .bgp_origin_witness import build_witness
        try:
            witness=build_witness(plan,topology,result)
        except (ValueError,KeyError,TypeError):
            pass
        else:
            value['native_alternate_origins']=[{k:r[k] for k in
                ('device','prefix','native_active_next_hops','other_declared_connected_origins')}
                for r in witness['native_alternate_origin_witnesses']]
    findings=[]
    # Preserve independently evidenced native violations; avoid uncertain BF cascades.
    names=('syntax_checker','protocol_scope','lab_ping_tester','bgp_export_tester') if known else tuple(reports)
    for name in names:
        for error in reports.get(name,{}).get('errors', []):
            if error.get('status')=='fail':
                findings.append(dict(error,tool=name))
    if not findings and not known:
        findings=result.get('errors', [])
    seen=set()
    for error in findings:
        key=(error.get('tool'),error.get('device'),error.get('property'))
        if key in seen:
            continue
        seen.add(key)
        value['root_findings'].append({k:compact(error[k]) for k in
            ('tool','device','property','expected','observed') if k in error})
        if len(value['root_findings'])==3:
            break
    value['finding_selection']='first3 unique root findings; full observations retained locally; not an exhaustive violation list'
    return value


def payload(initial, method, plan, result, topology):
    request=deepcopy(initial)
    request['format']=schema({d['id'] for d in plan['devices']},True)
    if method=='B1':
        raise ValueError('B1 cannot receive repair feedback')
    if method not in ('A1','A2'):
        raise ValueError('Unknown method')
    request['messages'] += [
        {'role':'assistant','content':json.dumps(plan,ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':'FAIL' if method=='A1' else json.dumps(
            observations(result,plan,topology),ensure_ascii=False,separators=(',',':'))}]
    return request
