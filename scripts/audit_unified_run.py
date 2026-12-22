"""Read-only evidence audit for unified pilots; never changes a verdict."""
import argparse,hashlib,json
from pathlib import Path


def read(path):return json.loads(Path(path).read_text())

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def audit(run):
    run=Path(run);state=read(run/'state.json');issues=[];warnings=[];records=[]
    required={'syntax_checker','protocol_scope','lab_ping_tester','batfish_verifier','bgp_export_tester'}
    for trajectory,t in state['trajectories'].items():
        saved=t['records'];method=trajectory.split('--')[1];initial_payload=None
        if method=='B1' and len(saved)>1:issues.append({'trajectory':trajectory,'error':'B1 received more than one generation'})
        for i,row in enumerate(saved):
            d=Path(row['directory']);payload=read(d/'payload.json');response=read(d/'raw-response.json');result=read(d/'result.json')
            def fail(message):issues.append({'trajectory':trajectory,'round':i,'error':message})
            if row['round']!=i or i>5:fail('Round numbering/budget mismatch')
            if digest(payload['messages'])!=row['messages_hash']:fail('Saved messages hash mismatch')
            if digest(payload['options'])!=row['options_hash']:fail('Saved options hash mismatch')
            if i==0:initial_payload=payload
            else:
                if payload['options']!=initial_payload['options']:fail('Options changed within trajectory')
                if method=='A1' and payload['messages'][-1]!={'role':'user','content':'FAIL'}:fail('A1 feedback is not literal FAIL')
            if result['status']!=row['status']:fail('Record/result verdict mismatch')
            reused=row.get('reused_failure_from')
            if reused:
                previous=next((r for r in saved[:i] if r['directory']==reused),None)
                if not previous or previous.get('candidate_hash')!=row.get('candidate_hash'):fail('Cached verdict candidate identity mismatch')
                elif read(Path(reused)/'result.json')!=result:fail('Cached verdict differs from source')
            reports=result.get('reports',[]);tools={r['tool']:r['status'] for r in reports}
            if result['status']=='pass' and (set(tools)!=required or any(s!='pass' for s in tools.values())):
                fail('Pass lacks all mandatory successful reports')
            if response.get('done_reason')!='stop' and row.get('materialization_valid'):fail('Incomplete response was materialized')
            if row.get('materialization_valid'):
                ir=read(d/'ir.json')
                # Recompute the historical semantic digest using its exact implementation.
                from a1_intent_routing.bgp_plan import semantic_digest
                if semantic_digest(ir)!=row.get('candidate_hash'):fail('Saved candidate identity mismatch')
            if i and method=='A2' and not saved[i-1].get('materialization_valid') and any(r.get('materialization_valid') for r in saved[:i-1]):
                warnings.append({'trajectory':trajectory,'round':i,'risk':'Feedback describes invalid latest output while assistant may contain an older valid IR; inspect payload/invalid raw together'})
            if i and method=='A2':
                feedback=json.loads(payload['messages'][-1]['content'])
                findings=feedback.get('findings',[])
                prev=read(Path(saved[i-1]['directory'])/'result.json')
                missing_origins=[e['property'] for e in prev.get('errors',[]) if e.get('property','').startswith('required_network:')]
                sent={f.get('property') for f in findings}
                hidden=[p for p in missing_origins if p not in sent]
                if hidden:warnings.append({'trajectory':trajectory,'round':i,'risk':'Missing-origin roots omitted from bounded feedback','properties':hidden})
            records.append({'trajectory':trajectory,'round':i,'status':result['status'],'output_complete':response.get('done_reason')=='stop',
                'materialized':row.get('materialization_valid'),'tools_actually_reached':list(tools) if not reused else [],
                'verdict_reused':bool(reused),'mandatory_full_verification':required<=set(tools)})
    # Validate initial parity across methods independently of generation randomness.
    initial={}
    for trajectory,t in state['trajectories'].items():
        if not t['records']:continue
        cid,method,repeat=trajectory.split('--');payload=read(Path(t['records'][0]['directory'])/'payload.json')
        key=cid+'--'+repeat
        if key in initial and initial[key]!=payload:issues.append({'trajectory':trajectory,'error':'Initial payload differs across methods'})
        initial[key]=payload
    return {'run':str(run),'verdicts_changed':False,'generation_calls':0,'integrity_pass':not issues,'issues':issues,
        'method_warnings':warnings,'restore':state['restore'],'inflight':state.get('inflight'),'records':records}


def main():
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('run',type=Path);parser.add_argument('--out',type=Path)
    args=parser.parse_args();value=audit(args.run)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in value.items() if k!='records'},ensure_ascii=False,indent=2))
    return 0 if value['integrity_pass'] else 2

if __name__=='__main__':raise SystemExit(main())
