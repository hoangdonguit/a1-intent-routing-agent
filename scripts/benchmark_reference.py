"""Offline contracts plus real syntax/Batfish reference checks; never calls an LLM."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.contracts import Topology,CaseOracle
from a1_intent_routing.verifiers import Evidence,syntax_checker
from a1_intent_routing.batfish import verify,dump
from a1_intent_routing.policy import check_protocols
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--split',choices=['dev','evaluation'],default='dev');p.add_argument('--case',nargs='*');p.add_argument('--tools',nargs='+',choices=['syntax','batfish'],default=['syntax','batfish']);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
manifest=json.loads((ROOT/'data/benchmark/manifest.json').read_text());rows=[]
for entry in manifest['entries']:
 if entry['split']!=a.split or (a.case and entry['case_id'] not in a.case):continue
 d=ROOT/entry['path'];public=json.loads((d/'public.json').read_text());t=Topology.from_dict(json.loads((d/public['topology']).read_text()));raw=json.loads((d/'oracle.json').read_text());oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},t);out=a.out/entry['case_id'];out.mkdir()
 frozen=out/'configs';frozen.mkdir()
 import shutil,hashlib
 for source in (d/'reference').glob('*.conf'):shutil.copyfile(source,frozen/source.name)
 dump(out/'public.json',public);dump(out/'oracle.json',raw)
 dump(out/'source-hashes.json',{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [d/'public.json',d/'oracle.json',*sorted((d/'reference').glob('*.conf'))]})
 configs={n.name:frozen/f'{n.name}.conf' for n in t.nodes if n.kind=='router'};reports=[]
 if 'syntax' in a.tools:reports.append(syntax_checker(configs,t,json.loads((ROOT/'labs/triangle3/images.lock.json').read_text()),Evidence(out/'syntax')).to_dict())
 if not reports or reports[-1]['status']=='pass':
  reports.append(check_protocols(t,configs,public['specification']['allowed_protocols'],fixed_asns=public['specification'].get('bgp',{}).get('asns')))
  if 'batfish' in a.tools:reports.append(verify(t,oracle,configs,out/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[])))
 status='environment_error' if any(r['status']=='environment_error' for r in reports) else 'fail' if any(r['status']=='fail' for r in reports) else 'pass'
 row={'case_id':entry['case_id'],'scope':a.tools,'status':status,'lab':'not_run','reports':reports};dump(out/'result.json',row);rows.append({k:row[k] for k in ('case_id','scope','status','lab')});print(row['case_id'],status,flush=True)
dump(a.out/'summary.json',{'records':rows,'scope':'requested tools only; never full case VERIFIED without lab/fault controls'})
sys.exit(2 if any(r['status']=='environment_error' for r in rows) else int(any(r['status']=='fail' for r in rows)))
