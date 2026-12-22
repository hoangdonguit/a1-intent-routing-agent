"""Repair context v1: feedback and assistant output refer to the same attempt.

Not wired into historical frozen runners. Initial messages remain unchanged;
latest raw model text is preserved, including invalid/truncated output. Never
silently substitute an older valid candidate while reporting a newer failure.
"""
from copy import deepcopy
import json
VERSION='latest-attempt-evidence-v1'


def request(initial,method,last_text,result,guard,feedback_groups,latest_plan=None):
    if method not in ('A1','A2'):raise ValueError('B1 must never receive repair feedback')
    payload=deepcopy(initial)
    payload['messages'] += [{'role':'assistant','content':last_text},{'role':'user','content':'FAIL'}]
    if method=='A1':
        context=guard.measure(payload)
        if not context['within_budget']:raise ValueError('Latest raw attempt exceeds context; no silent fallback')
        return payload,context
    # A validator failure concerns the latest raw wire, not a previously valid IR.
    validator_failure=any(e.get('tool')=='output_validator' for e in result.get('errors',[]))
    plan=None if validator_failure else latest_plan
    groups=feedback_groups(result,plan)
    if not groups:raise ValueError('No structured error evidence')
    # Missing origination is a prerequisite, ahead of cascaded local-route failures.
    priority=lambda g:0 if g.get('tool')=='output_validator' else (1 if g.get('property','').startswith('required_network:') else 2)
    groups=sorted(groups,key=priority)
    for count in range(min(8,len(groups)),0,-1):
        payload['messages'][-1]['content']=json.dumps({'status':result['status'],'findings':groups[:count]},ensure_ascii=False,separators=(',',':'))
        context=guard.measure(payload)
        if context['within_budget']:return payload,context
    raise ValueError('Latest raw output plus root evidence exceeds context; no silent fallback')
