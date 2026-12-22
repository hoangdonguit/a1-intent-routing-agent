"""Refine historical heuristic warnings using the actual saved assistant text.

Does not change grader/runner/verdict. Supports complete saved-response pilots.
"""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_unified_run import audit,read


def matches_latest(payload,response):
    messages=payload.get('messages',[])
    return len(messages)>=2 and messages[-2].get('role')=='assistant' and messages[-2].get('content')==response.get('message',{}).get('content')


def review(run):
    run=Path(run);value=audit(run);state=read(run/'state.json');confirmed=[];resolved=[]
    for warning in value['method_warnings']:
        t=state['trajectories'][warning['trajectory']];i=warning['round']
        current=Path(t['records'][i]['directory']);previous=Path(t['records'][i-1]['directory'])
        if matches_latest(read(current/'payload.json'),read(previous/'raw-response.json')):
            resolved.append(dict(warning,resolution='Actual assistant text exactly equals latest raw output; no stale-context substitution'))
        else:confirmed.append(warning)
    value['method_warnings']=confirmed;value['heuristic_warnings_resolved']=resolved
    transport=[]
    for key,t in state['trajectories'].items():
        for row in t['records']:
            d=Path(row['directory']);sent=d/'transport-request.json'
            if sent.exists():
                expected=dict(read(d/'payload.json'),stream=True);ok=read(sent)==expected
                transport.append({'trajectory':key,'round':row['round'],'actual_transport_payload_matches':ok})
                if not ok:value['issues'].append({'trajectory':key,'round':row['round'],'error':'Actual sent payload differs beyond declared stream flag'})
    value['transport_payload_checks']=transport;value['integrity_pass']=not value['issues'];return value

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('run',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();v=review(a.run)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v[k] for k in ('integrity_pass','method_warnings','heuristic_warnings_resolved')},ensure_ascii=False,indent=2))
