"""Evaluate an existing development candidate without mutating the lab."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.contracts import Topology,CaseOracle
from a1_intent_routing.batfish import verify
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',required=True,choices=['dev_static_01','dev_ospf_01','dev_path_regression_01']);p.add_argument('--configs',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
t=Topology.from_dict(json.loads((ROOT/'topologies/triangle3.json').read_text()))
o=CaseOracle.from_dict(json.loads((ROOT/f'data/oracles/dev/{a.case}.oracle.json').read_text()),t)
d=a.configs or ROOT/f'reference_configs/{a.case}/solution'
r=verify(t,o,{x.name:d/f'{x.name}.conf' for x in t.nodes if x.kind=='router'},a.out)
print(r['status'],r['errors']);sys.exit({'pass':0,'fail':1,'environment_error':2}[r['status']])
