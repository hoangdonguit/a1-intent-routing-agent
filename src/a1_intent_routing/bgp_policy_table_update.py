"""Complete model-selected policy/origin replacement, fixed valid peering scope."""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj,PlanError
from .dev_hybrid import schema as full_schema
from .bgp_inline_compiler_v3 import validate,render
VERSION='bgp-complete-policy-origin-tables-v1'


def schema(parent):
    devices={d['id'] for d in parent['devices']};full=full_schema(devices)
    prefixes=full['properties']['devices']['items']['properties']['originate']
    policies=deepcopy(full['properties']['policies'])
    policies['minItems']=policies['maxItems']=len(parent['policies'])
    policies['items']['properties']['id']={'type':'string','enum':[p['id'] for p in parent['policies']]}
    return obj({'version':{'enum':[VERSION]},'originate':{'type':'array','minItems':len(devices),'maxItems':len(devices),
        'items':obj({'device_id':{'enum':sorted(devices)},'prefixes':prefixes})},'policies':policies})


def apply(parent,wire):
    validate(parent,{d['id'] for d in parent['devices']})
    errors=list(Draft202012Validator(schema(parent)).iter_errors(wire))
    if errors:raise PlanError(errors[0].message)
    rows=wire['originate'];origins={r['device_id']:r['prefixes'] for r in rows}
    if len(origins)!=len(rows):raise PlanError('Duplicate origin device ID')
    if {p['id'] for p in wire['policies']}!={p['id'] for p in parent['policies']} or len({p['id'] for p in wire['policies']})!=len(wire['policies']):
        raise PlanError('Exactly the parent policy ID set required')
    result=deepcopy(parent);result['policies']=deepcopy(wire['policies'])
    for node in result['devices']:node['originate']=deepcopy(origins[node['id']])
    validate(result,set(origins))
    return result


def materialize(wire,devices,base,parent,repair=True):
    candidate=apply(parent,wire)
    return candidate,render(candidate,base)


def passthrough(parent):
    return {'version':VERSION,'originate':[{'device_id':d['id'],'prefixes':deepcopy(d['originate'])} for d in parent['devices']],
            'policies':deepcopy(parent['policies'])}
