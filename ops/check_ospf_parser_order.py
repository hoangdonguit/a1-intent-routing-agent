"""Four offline causal controls; reference configs never enter model payloads."""
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import run_dev_hybrid as common
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire


def reorder(text, interfaces_first):
    blocks=[];current=[]
    for line in text.splitlines():
        if line.startswith(('interface ','router ')):
            if current:blocks.append(current)
            current=[line]
        else:
            current.append(line)
    if current:blocks.append(current)
    headers=[b for b in blocks if not b[0].startswith(('interface ','router '))]
    interfaces=[b for b in blocks if b[0].startswith('interface ')]
    routers=[b for b in blocks if b[0].startswith('router ')]
    return '\n'.join(line for b in headers+(interfaces+routers if interfaces_first else routers+interfaces) for line in b)+'\n'


def main():
    common.checked(True)
    cid='dev_ospf_01';public,_,topology,base=common.load_public(ROOT,cid,'dev')
    entry=next(e for e in common.cases() if e['case_id']==cid);directory=ROOT/entry['path']
    state=common.read(common.OUT/'state.json');source=Path(state['trajectories'][cid+'--B1--0']['records'][0]['directory'])/'configs'
    reference={n:(directory/'reference'/(n+'.conf')).read_text() for n in base}
    model={n:(source/(n+'.conf')).read_text() for n in base}
    variants={'model_original':model,'model_interfaces_first':{n:reorder(t,True) for n,t in model.items()},
              'reference_original':reference,'reference_router_first':{n:reorder(t,False) for n,t in reference.items()}}
    out=ROOT/'runs/ospf-parser-order-controls-20261124-01'
    if out.exists():raise RuntimeError('Preserve old controls, no retry')
    with acquire(ROOT):
        out.mkdir();rows=[]
        raw=common.read(directory/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
        for label,configs in variants.items():
            d=out/label;d.mkdir();(d/'configs').mkdir()
            for node,text in configs.items():(d/'configs'/(node+'.conf')).write_text(text)
            # Command multiset must be preserved under reorder; this is not semantic proof.
            original=model if label.startswith('model') else reference
            for n in configs:
                assert sorted(configs[n].splitlines())==sorted(original[n].splitlines())
            result=verify(topology,oracle,{n:d/'configs'/(n+'.conf') for n in base},d/'batfish',
                          public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
            common.save(d/'result.json',result)
            rows.append({'control':label,'status':result['status'],
                         'parser_findings':[e for e in result['errors'] if e['property'] in ('initIssues','parse_warnings')],
                         'config_hashes':{n:common.sha(d/'configs'/(n+'.conf')) for n in base}})
            common.save(out/'summary.json',{'scope':'offline Batfish controls,0model calls,0lab,not a grader change','controls':rows})
            print(label,result['status'],'parser findings',len(rows[-1]['parser_findings']),flush=True)


if __name__=='__main__':main()
