"""Real Batfish calibration and seeded faults; no Containerlab mutation."""
import importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.contracts import Topology,CaseOracle
from a1_intent_routing.batfish import verify,dump
spec=importlib.util.spec_from_file_location('verifiers',ROOT/'scripts/verify_dev.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=False)
t=Topology.from_dict(json.loads((ROOT/'topologies/triangle3.json').read_text()));rows=[]
jobs=[('dev_static_01','reference','pass'),('dev_ospf_01','reference','pass'),('dev_path_regression_01','reference','pass'),('dev_static_01','syntax','environment_error'),('dev_static_01','missing_route','fail'),('dev_static_01','wrong_path','fail'),('dev_path_regression_01','regression','fail'),('dev_static_01','ecmp','fail')]
for idx,(cid,variant,expected) in enumerate(jobs):
 source=ROOT/f'reference_configs/{cid}/solution'
 if variant!='reference':source=v.seeded(source,root/f'seed-{variant}',variant)
 oracle=CaseOracle.from_dict(json.loads((ROOT/f'data/oracles/dev/{cid}.oracle.json').read_text()),t)
 report=verify(t,oracle,{n.name:source/f'{n.name}.conf' for n in t.nodes if n.kind=='router'},root/f'{idx}-{variant}')
 rows.append({'case_id':cid,'variant':variant,'expected':expected,'observed':report['status'],'assertion_pass':report['status']==expected,'report':str(root/f'{idx}-{variant}/report.json')})
 print(cid,variant,report['status'],flush=True)
dump(root/'suite.json',{'entries':rows,'all_assertions_pass':all(r['assertion_pass'] for r in rows),'scope':'Batfish model only; lab comparison needs separate real lab records'})
sys.exit(0 if all(r['assertion_pass'] for r in rows) else 1)
