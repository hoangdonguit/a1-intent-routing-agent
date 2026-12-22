"""Counterfactual diagnostic copies only: isolate remote-as context placement, no LLM repair claim."""
import argparse
from pathlib import Path
import re
from dev_remediation_pilot import ROOT,read,save,sha,check_candidate
from a1_intent_routing.run_lock import acquire


def counterfactual(text):
    lines=text.splitlines();starts=[i for i,x in enumerate(lines) if x.strip()=='address-family ipv4 unicast'];ends=[i for i,x in enumerate(lines) if x.strip()=='exit-address-family']
    if len(starts)!=1 or len(ends)!=1 or starts[0]>=ends[0]:
        raise ValueError('Diagnostic supports exactly one IPv4 address-family')
    start,end=starts[0],ends[0]
    moved=[i for i,x in enumerate(lines) if start<i<end and re.fullmatch(r'neighbor\s+\S+\s+remote-as\s+\S+',x.strip())]
    if not moved:raise ValueError('No remote-as after address-family')
    result=[]
    for i,line in enumerate(lines):
        if i==start:result.extend(' '+lines[j].strip() for j in moved)
        if i not in moved:result.append(line)
    return '\n'.join(result)+'\n',moved


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    source=ROOT/'runs/bgp-deny-policy-v9-20261117/generation'
    with acquire(ROOT):
        a.out.mkdir(parents=True,exist_ok=False);rows=[];feedback={}
        for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
            parent=source/cid;record=read(parent/'record.json')
            configs={p.name:sha(p) for p in (parent/'candidate').glob('*.conf')}
            assert configs==record['candidate_sha256']
            original=check_candidate(cid,parent/'candidate',a.out/'original-feedback'/cid)
            if original['status']!='fail':raise RuntimeError('Original candidate no longer reproduces failure')
            feedback[cid]={'candidate_sha256':configs,'result':str((a.out/'original-feedback'/cid/'result.json').resolve())}
            target=a.out/'counterfactual'/cid/'configs';target.mkdir(parents=True)
            moved={}
            for p in (parent/'candidate').glob('*.conf'):
                text,positions=counterfactual(p.read_text());(target/p.name).write_text(text);moved[p.name]=[x+1 for x in positions]
            result=check_candidate(cid,target,a.out/'counterfactual'/cid/'verification')
            row={'case_id':cid,'source_record':str(parent/'record.json'),'source_record_sha256':sha(parent/'record.json'),
                 'original_status':original['status'],'original_tools':{r['tool']:r['status'] for r in original['reports']},
                 'derived_status':result['status'],'derived_gate':result.get('gate'),'derived_tools':{r['tool']:r['status'] for r in result['reports']},
                 'moved_source_lines':moved,'derived_errors':[{'device':e.get('device'),'property':e.get('property')} for e in result.get('errors',[])],
                 'scope':'Diagnostic copy, only moving existing remote-as declarations before IPv4 AF. Not model output or successful model repair; no lab.'}
            rows.append(row);save(a.out/'progress.json',rows);print(row,flush=True)
        save(a.out/'feedback-manifest.json',{'entries':feedback,'source_sha256':{str(p):sha(p) for p in sorted((ROOT/'src').rglob('*.py'))},'scope':'Fresh real-tool feedback for exact unchanged v9 candidates; not derived copies'})
        save(a.out/'summary.json',{'scope':'counterfactual diagnosis only; no generated model configs modified, no full lab pass claim','records':rows})


if __name__=='__main__':main()
