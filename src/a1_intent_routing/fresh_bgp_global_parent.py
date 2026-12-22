"""Global IR parent transport: preserve unattached sentinels and policy IDs."""
from copy import deepcopy
from pathlib import Path
import json
from . import bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from .fresh_bgp_flow import target_keys,control
VERSION='fresh-global-parent-transport-v1'
class ContextCapacityError(ValueError):pass
class RequestBuildError(ValueError):pass

def patch_request(initial,parent,frame,parent_id,atomic_prompt,guard,rejected=None):
    # Atomic codec already accepts global IR. Never synthesize a policy for none.
    binding=admission.bind(parent,parent_id)
    p=deepcopy(initial);p['options']['num_predict']=1536
    p['format']=atomic.schema({d['id'] for d in parent['devices']})
    p['messages'][0]['content']=atomic_prompt
    try:
        report=json.loads(Path(frame['result']).read_text())
        body=admission.feedback(frame,target_keys(frame),'control',rejected,
                               control_findings=control.feedback_groups(report,parent))
        p['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],
            'parent_sha256':binding['parent_sha256'],'current_ir':parent},ensure_ascii=False,separators=(',',':'))},
            {'role':'user','content':json.dumps(body,ensure_ascii=False,separators=(',',':'))}]
    except (ValueError,KeyError,TypeError) as exc:raise RequestBuildError(str(exc)) from exc
    measured=guard.measure(p)
    if not measured['within_budget']:raise ContextCapacityError('Measured Control request exceeds context; no silent trimming: '+json.dumps(measured))
    return p,binding,measured
