"""Single explicit policy replacement; ID chosen by model, other objects fixed."""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj,PlanError
from .bgp_policy_table_update import schema as table_schema
from .bgp_inline_compiler_v3 import validate,render
VERSION='single-existing-policy-object-v1'


def schema(parent):
    policy=table_schema(parent)['properties']['policies']['items']
    return obj({'version':{'enum':[VERSION]},'policy':policy})


def apply(parent,wire):
    errors=list(Draft202012Validator(schema(parent)).iter_errors(wire))
    if errors:raise PlanError(errors[0].message)
    result=deepcopy(parent);selected=wire['policy']
    index=next(i for i,p in enumerate(result['policies']) if p['id']==selected['id'])
    result['policies'][index]=deepcopy(selected)
    validate(result,{d['id'] for d in result['devices']})
    return result


def materialize(wire,devices,base,parent,repair=True):
    candidate=apply(parent,wire);return candidate,render(candidate,base)
