"""Public benchmark loading and mode construction, isolated from evaluator-only files."""
from dataclasses import asdict
from copy import deepcopy
import json,hashlib
from pathlib import Path
from .contracts import Topology,CaseInput
from .one_pass import build_request


def effective_settings(settings, output_budget=None, context_window=None):
    """Per-run output cap; leave caller settings and the default manifest intact."""
    result = deepcopy(settings)
    if output_budget is not None:
        if type(output_budget) is not int or output_budget <= 0:
            raise ValueError('Output budget must be a positive integer')
        result['options']['num_predict'] = output_budget
        if 'context_policy' in result:
            result['context_policy']['reserve_output_tokens'] = output_budget
    if context_window is not None:
        maximum = result.get('model', {}).get('maximum_context')
        if type(context_window) is not int or context_window <= 0 or maximum is not None and context_window > maximum:
            raise ValueError('Context window must be a positive integer within the model limit')
        result['options']['num_ctx'] = context_window
        estimate = result.get('kv_estimate')
        if estimate and estimate.get('context') and estimate.get('estimated_kv_bytes') is not None:
            estimate['estimated_kv_bytes'] = estimate['estimated_kv_bytes'] * context_window // estimate['context']
            estimate['context'] = context_window
    return result


def select_prompt(root, version='frr-system-v1'):
    """Select only a versioned prompt; record and verify both variant hashes."""
    root = Path(root)
    catalog = json.loads((root/'prompts/variants.json').read_text())['variants']
    if version not in catalog:
        raise ValueError('Unknown prompt version: '+version)
    for item in catalog.values():
        if hashlib.sha256((root/item['path']).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Prompt hash mismatch: '+item['version'])
    selected = catalog[version]
    return (root/selected['path']).read_text(), selected, catalog


def load_public(root,case_id,split):
    root=Path(root)
    manifest=json.loads((root/'data/benchmark/manifest.json').read_text())
    matches=[e for e in manifest['entries'] if e['case_id']==case_id and e['split']==split]
    if len(matches)!=1:raise ValueError('Unknown or ambiguous benchmark case/split')
    directory=root/matches[0]['path']
    public=json.loads((directory/'public.json').read_text())
    topology=Topology.from_dict(json.loads((directory/public['topology']).read_text()))
    spec=public['specification']
    raw={'case_id':case_id,'task_group':public['task_group'],'split':'eval' if split=='evaluation' else 'dev','intent':public['intent_vi'],'topology':public['topology'],'constraints':spec['traffic'],'routing_requirements':[]}
    case=CaseInput.from_dict(raw,topology)
    base={n.name:(directory/'base'/f'{n.name}.conf').read_text() for n in topology.nodes if n.kind=='router'}
    return public,case,topology,base


def model_request(root,case_id,split,mode,settings,system_prompt=None):
    public,case,topology,base=load_public(root,case_id,split)
    request=build_request(case,topology,base,settings)
    if system_prompt is not None:
        request['messages'][0]['content']=system_prompt
    payload=json.loads(request['messages'][1]['content'])
    payload.pop('constraints');payload.pop('routing_requirements')
    if mode=='structured':
        payload.pop('intent');payload['specification']=public['specification']
    elif mode=='vietnamese':
        # Fixed ASN assignment is network environment, not a synthesized policy.
        if 'bgp' in public['specification']:payload['fixed_asns']=public['specification']['bgp']['asns']
    else:raise ValueError('Unknown input mode')
    request['messages'][1]['content']=json.dumps(payload,ensure_ascii=False,separators=(',',':'))
    return public,topology,request
