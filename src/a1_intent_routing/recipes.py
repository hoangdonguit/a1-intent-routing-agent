"""Predeclared dev recipe selected by public task group, never oracle or trial outcome."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from .benchmark import model_request
from .topology_view import bgp_host_lan_view


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def recipe_request(root,cid,split,mode,settings,version='task-aware-dev-v1'):
    root=Path(root)
    if version!='task-aware-dev-v1' or split!='dev' or mode!='vietnamese':
        raise ValueError('Task-aware recipe is dev Vietnamese only; freeze/acceptance required before evaluation')
    path=root/'configs'/f'{version}.json';recipe=json.loads(path.read_text())
    if recipe['version']!=version or recipe['split']!=split or recipe['input_mode']!=mode or recipe.get('feedback_contract')!='explicit-a2-v2':
        raise ValueError('Recipe metadata mismatch')
    for selection in recipe['groups'].values():
        if not (root/selection['prompt_path']).resolve().is_relative_to((root/'prompts').resolve()):
            raise ValueError('Recipe prompts must be inside versioned prompts directory')
        if digest(root/selection['prompt_path'])!=selection['prompt_sha256']:
            raise ValueError('Recipe prompt hash mismatch: '+selection['prompt_path'])
    public,topology,_=model_request(root,cid,split,mode,settings)
    group=public['task_group'];selected=recipe['groups'][group]
    public,topology,request=model_request(root,cid,split,mode,settings,system_prompt=(root/selected['prompt_path']).read_text())
    if selected['topology_view']=='bgp-host-lans':
        body=json.loads(request['messages'][1]['content'])
        body['topology']=bgp_host_lan_view(body['topology'],body['fixed_asns'])
        request['messages'][1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
    elif selected['topology_view']!='unchanged':raise ValueError('Unknown public topology view')
    metadata={'recipe_version':version,'recipe_path':str(path.relative_to(root)),'recipe_sha256':digest(path),
              'task_group':group,**deepcopy(selected),
              'initial_request_sha256':hashlib.sha256(json.dumps(request,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
    return public,topology,request,metadata
