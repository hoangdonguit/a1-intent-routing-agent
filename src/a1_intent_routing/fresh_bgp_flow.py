"""Adapters for fresh global IR -> existing atomic/pre-post repair controller."""
from copy import deepcopy
from pathlib import Path
import json
from . import bgp_plan,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from .repair_evidence import request as repair_output
from . import unified_bgp_inline_v6 as control
VERSION='fresh-bgp-control-atomic-prepost-v1'


def initial_request(public_request,settings,prompt,devices):
    p=deepcopy(public_request);p.update(model=settings['model'],options=deepcopy(settings['options']),keep_alive=settings['keep_alive'],think=settings['think'])
    p['format']=bgp_plan.schema(devices);p['messages'][0]={'role':'system','content':prompt.strip()}
    return p


def parse_initial(response,devices):
    if response.get('done') is not True or response.get('done_reason')!='stop':raise bgp_plan.PlanError('Incomplete full IR output; schema/network checks not run')
    try:ir=bgp_plan.unique_json(response['message']['content'])
    except (ValueError,KeyError,TypeError) as exc:raise bgp_plan.PlanError('JSON parse error: '+str(exc)) from exc
    bgp_plan.validate(ir,set(devices));return ir


def output_repair_request(initial,last_text,result,guard):
    return repair_output(initial,'A2',last_text,result,guard,control.feedback_groups,None)


def target_keys(frame):
    return sorted(k for k,o in frame['observations'].items() if o['status']=='fail' and o['quality']=='verified')


def patch_request(initial,parent,frame,parent_id,atomic_prompt,guard,rejected=None):
    from .unified_bgp_inline import view
    binding=admission.bind(parent,parent_id)
    p=deepcopy(initial);p['format']=atomic.schema({d['id'] for d in parent['devices']});p['messages'][0]['content']=atomic_prompt
    report=json.loads(Path(frame['result']).read_text())
    current=control.feedback_groups(report,parent)
    body=admission.feedback(frame,target_keys(frame),'control',rejected,control_findings=current)
    p['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'current_ir':view(parent)},ensure_ascii=False,separators=(',',':'))},
        {'role':'user','content':json.dumps(body,ensure_ascii=False,separators=(',',':'))}]
    measured=guard.measure(p)
    if not measured['within_budget']:raise ValueError('Control feedback/current parent exceeds context; no silent trimming')
    return p,binding,measured


def with_render_observation(frame,scope,stage_path,rendered):
    """Same scoped procedural assertion in partial and complete snapshots.

    This does not change any grader report/verdict. It allows a validated IR
    that cannot render to be repaired without pretending network checks ran.
    """
    f=deepcopy(frame)
    c={'device':None,'property':'pipeline.render','property_id':'pipeline:render','expected':'FRR materialization succeeds',
        'observed':rendered,'status':'pass' if rendered else 'fail','quality':'verified','tool':'pipeline_renderer','evidence':[str(stage_path)]}
    k=admission.property_key(scope,'pipeline_renderer',c);f['observations'][k]=dict(c,key=k)
    f['files'][str(stage_path)]=admission.sha(stage_path)
    return admission.seal(f)


def infrastructure_blocked(result):
    # A model can change unsupported origination, but cannot repair an API,
    # command execution or missing-dependency failure. Original E is retained.
    if result.get('gate')=='environment':return True
    for report in result.get('reports',[]):
        if report.get('status')=='environment_error':
            if report['tool']!='batfish_verifier':return True
            if any(c.get('status')=='environment_error' and c.get('property')!='bgp_origination_coverage' for c in report.get('checks',[])):return True
    return any(e.get('property') in ('batfish_environment','evaluator_environment','export_coverage') for r in result.get('reports',[]) for e in r.get('errors',[]))
