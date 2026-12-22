"""Opt-in literal global-policy edits, atomic conflict check, no routing solver."""
from copy import deepcopy
from jsonschema import Draft202012Validator
from . import bgp_actions as legacy
from .bgp_plan import PlanError
VERSION='bgp-global-actions-atomic-v1'
def schema(devices):
    s=legacy.schema(devices);s['properties']['version']={'enum':[VERSION]};return s

def apply(parent,patch):
    errors=list(Draft202012Validator(schema({d['id'] for d in parent['devices']})).iter_errors(patch))
    if errors:raise PlanError(errors[0].message)
    targets=[]
    for i,a in enumerate(patch['actions']):
        op=a['op']
        if op in ('put_policy','remove_policy'):target=('policy',a['policy']['id'] if op=='put_policy' else a['policy_id'])
        elif op in ('put_peer','remove_peer'):target=('device',a['device_id'],'peer',a['peer']['id'] if op=='put_peer' else a['peer_id'])
        elif op=='set_binding':target=('device',a['device_id'],'peer',a['peer_id'],a['direction'])
        else:target=('device',a['device_id'],op)
        for previous in targets:
            if target[:len(previous)]==previous or previous[:len(target)]==target:raise PlanError('Duplicate/overlapping global transaction target',f'$.actions.{i}')
        targets.append(target)
    wire=deepcopy(patch);wire['version']=legacy.VERSION
    return legacy.apply(parent,wire)

from .bgp_inline_compiler_v3 import render
