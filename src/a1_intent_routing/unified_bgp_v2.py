"""Public-input BGP synthesis with method-independent repair contracts."""
from copy import deepcopy
import json
from .bgp_plan import obj,PlanError,semantic_digest,digest
from .bgp_inline_compiler_v3 import validate,render
from . import dev_hybrid as legacy
from . import bgp_policy_table_update as tables,single_policy_update as single
VERSION='unified-public-bgp-v2-located-errors'
MODEL='qwen3:4b-instruct-2507-q4_K_M'
MODEL_DIGEST='0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0'
OPTIONS=deepcopy(legacy.OPTIONS)


def schema(devices,repair=False):
    full=legacy.schema(devices)
    if not repair:return full
    policy=deepcopy(full['properties']['policies']['items'])
    origin=full['properties']['devices']['items']['properties']['originate']
    table=obj({'version':{'enum':[tables.VERSION]},'policies':full['properties']['policies'],
        'originate':{'type':'array','minItems':len(devices),'maxItems':len(devices),
          'items':obj({'device_id':{'enum':sorted(devices)},'prefixes':origin})}})
    return {'oneOf':[obj({'kind':{'enum':['plan']},'plan':full}),
        obj({'kind':{'enum':['tables']},'tables':table}),obj({'kind':{'enum':['policy']},'policy':policy})]}


def materialize(wire,devices,base,parent=None,repair=False):
    from jsonschema import Draft202012Validator
    errors=list(Draft202012Validator(schema(devices,repair)).iter_errors(wire))
    if errors:raise PlanError(errors[0].message)
    if not repair:plan=deepcopy(wire)
    elif wire['kind']=='plan':plan=deepcopy(wire['plan'])
    elif parent is None:raise PlanError('No valid parent; a full plan is required')
    elif wire['kind']=='tables':plan=tables.apply(parent,wire['tables'])
    else:plan=single.apply(parent,{'version':single.VERSION,'policy':wire['policy']})
    validate(plan,set(devices));return plan,render(plan,base)


def initial(root,cid,settings):
    from .benchmark import model_request
    from .topology_view import bgp_host_lan_view
    root=__import__('pathlib').Path(root)
    public,topology,request=model_request(root,cid,'dev','vietnamese',settings,
        system_prompt=(root/'prompts/unified-bgp-v1.txt').read_text())
    if public['task_group']!='ebgp_prefix':raise ValueError('BGP profile only')
    body=json.loads(request['messages'][1]['content'])
    body['topology']=bgp_host_lan_view(body['topology'],body['fixed_asns'])
    request['messages'][1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
    request['format']=schema({n.name for n in topology.nodes if n.kind=='router'})
    return request


def validation_errors(exc, wire):
    """Describe the model's own cross-references without repairing any choice.

    Compiler v3 validates router-local projections, so its numeric device
    index is not a reliable global index. Enumerate the original model IR.
    """
    plan = wire.get('plan', wire) if isinstance(wire, dict) else None
    if isinstance(plan, dict) and isinstance(plan.get('devices'), list) and isinstance(plan.get('policies'), list):
        known = sorted(p['id'] for p in plan['policies'] if isinstance(p, dict) and isinstance(p.get('id'), str))
        failures = []
        for i, node in enumerate(plan['devices']):
            if not isinstance(node, dict) or not isinstance(node.get('peers'), list):
                continue
            for j, peer in enumerate(node['peers']):
                if not isinstance(peer, dict):
                    continue
                for direction in ('import', 'export'):
                    value = peer.get(direction)
                    if isinstance(value, str) and value != 'none' and value not in known:
                        failures.append({'tool': 'output_validator', 'property': 'undefined_policy_reference',
                            'device': node.get('id'), 'path': f'$.devices.{i}.peers.{j}.{direction}',
                            'peer_id': peer.get('id'), 'peer_address': peer.get('address'),
                            'direction': direction, 'observed': value,
                            'expected': {'declared_policy_ids': known, 'unattached_sentinel': 'none'}})
        if failures:
            return failures
    path = getattr(exc, 'path', '$')
    if not isinstance(path, str):
        path = '$.' + '.'.join(map(str, path))
    return [{'tool': 'output_validator', 'property': 'output_contract',
             'path': path, 'observed': str(exc)}]


def feedback_groups(result,plan):
    """Bound root location from current model objects, not expected configs."""
    groups=[];policies={p['id']:p for p in plan['policies']} if plan else {}
    errors=sorted(result.get('errors',[]),key=lambda e:(
        0 if e.get('tool') in ('output_validator','syntax_checker','protocol_scope','bgp_public_precheck') else
        1 if e.get('property','').startswith('export_policy:') else 2))
    for error in errors:
        prop=error.get('property','')
        if plan and prop.startswith('all_export_blocked:'):
            prefix=prop.split(':',1)[1];locations=[]
            for policy in policies.values():
                peers=[{'device':d['id'],'peer_id':p['id']} for d in plan['devices'] for p in d['peers'] if p['export']==policy['id'] and p['ipv4']]
                if not peers:continue
                rule=next((r for r in policy['rules'] if r['prefix']==prefix),None)
                action=rule['action'] if rule else policy['default']
                if action=='deny':locations.append({'policy_id':policy['id'],'field':'rules' if rule else 'default',
                    'rule_id':rule['id'] if rule else None,'observed_action':action,'bound_peers':peers})
            groups.append({'tool':error.get('tool'),'property':prop,'expected':error.get('expected'),
                           'prefix':prefix,'locations':locations})
        elif plan and prop=='bgp_origination_coverage':
            rows=[]
            for gap in error.get('observed',[]):
                node=next((d for d in plan['devices'] if d['id']==gap.get('device')),None)
                if node is not None and gap.get('prefix') in node['originate']:
                    rows.append({'device':node['id'],'prefix':gap['prefix'],'already_configured':True})
            groups.append({'tool':error.get('tool'),'property':prop,'existing_unsupported_statements':rows,
                'meaning':'Not missing prefixes or invalid FRR; choose an equivalent representation that preserves public requirements and can be verified.'})
        elif plan and prop.startswith('export_policy:'):
            _,address,prefix=prop.split(':',2)
            node=next((d for d in plan['devices'] if d['id']==error.get('device')),None)
            peer=next((p for p in node['peers'] if p['address']==address),None) if node else None
            finding={k:error[k] for k in ('tool','device','property','expected','observed') if k in error}
            if peer:
                policy=policies.get(peer['export']);rule=next((r for r in policy['rules'] if r['prefix']==prefix),None) if policy else None
                finding['location']={'policy_id':peer['export'],'peer_id':peer['id'],
                    'direction':'export','field':'rules' if rule else 'default','rule_id':rule['id'] if rule else None}
            groups.append(finding)
        else:
            finding={k:error[k] for k in ('tool','device','property','expected','observed','object_ids','path','peer_id','peer_address','direction') if k in error}
            # Bounded scalar diagnostics; raw observations stay in result artifacts.
            for key in ('expected','observed'):
                if key in finding and len(json.dumps(finding[key],ensure_ascii=False))>700:
                    finding[key]={'truncated_observation':json.dumps(finding[key],ensure_ascii=False)[:700]}
            groups.append(finding)
    return groups


def repair_request(initial,method,plan,last_text,result,guard,devices,bgp=True):
    if method not in ('A1','A2'):raise ValueError('B1 never receives feedback')
    request=deepcopy(initial)
    if bgp:request['format']=schema(devices,True)
    own=json.dumps(plan,ensure_ascii=False,separators=(',',':')) if plan is not None else last_text
    request['messages'] += [{'role':'assistant','content':own},{'role':'user','content':'FAIL'}]
    if method=='A1':
        measured=guard.measure(request)
        if not measured['within_budget']:raise ValueError('A1 context overflow before call')
        return request,measured
    groups=feedback_groups(result,plan)
    if not groups:raise ValueError('Failure has no structured evidence')
    for count in range(min(len(groups),8),0,-1):
        body={'status':result['status'],'findings':groups[:count],
              'selection':'bounded root observations; full result retained locally'}
        request['messages'][-1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
        measured=guard.measure(request)
        if measured['within_budget']:return request,measured
    raise ValueError('Initial input/current choices plus one root finding exceed context budget')


def stop(method,index,result,repeated):
    if result['status']=='pass':return 'initial_pass' if index==0 else 'repaired_pass'
    if method=='B1':return 'one_pass_complete'
    if repeated:return 'stagnated'
    if result['status']=='environment_error':
        if not result.get('repairable_coverage'):return 'tool_environment'
        if index==5:return 'coverage_budget_exhausted'
    if index==5:return 'budget_exhausted'
    return None
