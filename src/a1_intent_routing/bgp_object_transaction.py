"""Atomic object-edit v2: explicit replacements, no duplicate/overlapping writes.

Opt-in codec, not a change to historical v6 or diagnostic verdicts.
"""
from copy import deepcopy
from jsonschema import Draft202012Validator
from . import bgp_inline_compiler_v3 as legacy
from .bgp_inline_policy import schema as old_schema,VERSION as OLD_VERSION
from .bgp_plan import PlanError
VERSION='bgp-inline-policy-actions-v2-atomic'


def schema(devices):
    value=deepcopy(old_schema(devices));value['properties']['version']={'enum':[VERSION]}
    for variant in value['properties']['actions']['items']['oneOf']:
        if 'prefixes' in variant['properties']:
            variant['properties']['prefixes']['description']='Complete replacement list, not append. Include all prefixes desired after the transaction.'
    return value


def apply(source,wire):
    devices={d['id'] for d in source['devices']}
    errors=list(Draft202012Validator(schema(devices)).iter_errors(wire))
    if errors:raise PlanError(errors[0].message,'$.'+'.'.join(map(str,errors[0].path)))
    touched=[]
    for i,action in enumerate(wire['actions']):
        op=action['op'];device=action['device_id']
        if op=='set_asn':target=(device,'asn')
        elif op=='set_originate':target=(device,'originate')
        elif op=='put_peer':target=(device,'peer',action['peer']['id'])
        elif op=='remove_peer':target=(device,'peer',action['peer_id'])
        else:target=(device,'peer',action['peer_id'],action['direction'])
        for prior,j in touched:
            if target[:len(prior)]==prior or prior[:len(target)]==target:
                raise PlanError('Duplicate/overlapping replacement target; consolidate decisions explicitly. Conflicts with action '+str(j),f'$.actions.{i}')
        touched.append((target,i))
    lowered=deepcopy(wire);lowered['version']=OLD_VERSION
    return legacy.apply(source,lowered)

render=legacy.render
