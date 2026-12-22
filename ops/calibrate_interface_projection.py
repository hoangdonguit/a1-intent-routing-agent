"""Offline validation of an opt-in forward-declaration parser projection."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import run_dev_hybrid as common
from a1_intent_routing.frr_interface_predeclare import project,VERSION
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.verifiers import syntax_checker,Evidence
from a1_intent_routing.run_lock import acquire


def main():
    common.checked(True)
    prior=ROOT/'runs/ospf-parser-order-controls-20261124-01'
    out=ROOT/'runs/ospf-interface-projection-controls-20261124-01'
    if out.exists():raise RuntimeError('Preserve prior calibration')
    cid='dev_ospf_01';public,_,topology,base=common.load_public(ROOT,cid,'dev')
    directory=ROOT/next(e['path'] for e in common.cases() if e['case_id']==cid)
    raw=common.read(directory/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
    entries=[('model_original','fail'),('model_interfaces_first','fail'),
             ('reference_original','pass'),('reference_router_first','pass'),('undefined_interface','environment_error')]
    with acquire(ROOT):
        out.mkdir();rows=[]
        for label,expected in entries:
            source=prior/('reference_original' if label=='undefined_interface' else label)/'configs'
            configs={n:(source/(n+'.conf')).read_text() for n in base}
            if label=='undefined_interface':configs['R1']+='\nrouter ospf\n passive-interface eth9\nexit\n'
            d=out/label;d.mkdir();(d/'source').mkdir();(d/'projected').mkdir();provenance={}
            for n,text in configs.items():
                projected,record=project(text)
                assert projected.endswith(text)
                (d/'source'/(n+'.conf')).write_text(text);(d/'projected'/(n+'.conf')).write_text(projected)
                provenance[n]=record
            common.save(d/'projection.json',provenance)
            paths={n:d/'projected'/(n+'.conf') for n in base}
            syntax=syntax_checker(paths,topology,common.read(ROOT/'labs/triangle3/images.lock.json'),Evidence(d/'syntax')).to_dict()
            common.save(d/'syntax.json',syntax)
            bf=verify(topology,oracle,paths,d/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
            common.save(d/'result.json',bf)
            # Undefined-interface parser rejection may also be a native syntax failure.
            ok=bf['status']==expected and (syntax['status']=='pass' or label=='undefined_interface')
            rows.append({'control':label,'expected_batfish':expected,'observed_batfish':bf['status'],
                         'syntax_status':syntax['status'],'assertion_pass':ok,
                         'result':str(d/'result.json'),'projection':provenance})
            common.save(out/'summary.json',{'version':VERSION,'scope':'offline parser/daemon+Batfish calibration only; no native routing-equivalence claim or default adapter change',
                        'controls':rows,'all_assertions_pass':len(rows)==5 and all(r['assertion_pass'] for r in rows)})
            print(label,'FRR',syntax['status'],'BF',bf['status'],'control',ok,flush=True)
            if not ok:raise RuntimeError('Projection calibration failed; preserve result')


if __name__=='__main__':main()
