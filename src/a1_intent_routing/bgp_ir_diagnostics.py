"""Collect actual IR contract defects without changing model decisions."""
import json
from ipaddress import IPv4Address,IPv4Network
from copy import deepcopy
from .bgp_plan import schema,unique_json

def findings(raw,devices):
    from jsonschema import Draft202012Validator
    try:ir=unique_json(raw)
    except (ValueError,TypeError):return []
    errors=[]
    def add(path,message):
        errors.append({'tool':'output_validator','property':'output_contract','path':path,'observed':message})
    for e in sorted(Draft202012Validator(schema(devices)).iter_errors(ir),key=lambda e:str(list(e.path))):
        add('$.'+'.'.join(map(str,e.path)),e.message)
    if errors:return errors[:16]
    def distinct(items,path):
        seen=set()
        for i,item in enumerate(items):
            if item['id'] in seen:add(f'{path}.{i}.id','Object IDs must be unique within this collection')
            seen.add(item['id'])
    def prefix(value,path):
        try:IPv4Network(value,strict=True)
        except ValueError:add(path,'Expected canonical IPv4 prefix; policy default is a separate action, not a prefix rule')
    distinct(ir['devices'],'$.devices');distinct(ir['policies'],'$.policies')
    if {d['id'] for d in ir['devices']}!=set(devices):add('$.devices','Exactly public device set required')
    known={p['id'] for p in ir['policies']}
    if 'none' in known:add('$.policies','Policy ID none is reserved')
    for i,p in enumerate(ir['policies']):
        distinct(p['rules'],f'$.policies.{i}.rules')
        for j,r in enumerate(p['rules']):prefix(r['prefix'],f'$.policies.{i}.rules.{j}.prefix')
    for i,d in enumerate(ir['devices']):
        distinct(d['peers'],f'$.devices.{i}.peers');seen=set()
        for j,v in enumerate(d['originate']):prefix(v,f'$.devices.{i}.originate.{j}')
        for j,p in enumerate(d['peers']):
            path=f'$.devices.{i}.peers.{j}'
            try:IPv4Address(p['address'])
            except ValueError:add(path+'.address','Expected IPv4 peer address')
            if p['address'] in seen:add(path+'.address','Duplicate peer address')
            seen.add(p['address'])
            for direction in ('import','export'):
                if p[direction]!='none' and p[direction] not in known:add(path+'.'+direction,'Undefined policy ID')
    return errors[:16]

def report_with_findings(report,raw,devices):
    result=deepcopy(report);extra=findings(raw,devices)
    if extra:result['errors']=extra
    return result
