"""Read-only v5 re-evaluation with exact saved lab/configs; never rewrite original verdicts."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import read,save,sha,check_candidate
from a1_intent_routing.evaluation import combine
from a1_intent_routing.batfish import ADAPTER_VERSION
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.bgp_origin_coverage import origination_gaps
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-origin-v5-regrade-20261118'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            if OUT.exists():raise RuntimeError('Preserve existing regrade')
            entries=[];files=[]
            for source in ['bgp-semantic-calibration-20261118','bgp-compiler-lab-20261118']:
                summary=ROOT/'runs'/source/'replay/summary.json';data=read(summary)
                if data['first_error'] or any(r.get('exit_code')!=0 for r in data['restore']):raise RuntimeError('Saved lab incomplete')
                files.append(summary)
                for row in data['records']:
                    if 'configs' not in row:continue # Truncated output: no Batfish or lab config exists.
                    result=read(Path(row['result']));lab=next((r for r in result.get('reports',[]) if r['tool']=='lab_ping_tester'),None)
                    if lab is None:continue # Syntax gate failed; retain its existing fail, no saved lab to reuse.
                    configs=Path(row['configs']);materialized=Path(row['result']).parent/'configs'
                    if {p.name:sha(p) for p in configs.glob('*.conf')}!={p.name:sha(p) for p in materialized.glob('*.conf')}:raise RuntimeError('Saved lab/config mismatch')
                    entries.append({'label':source+'--'+row['label'],'case_id':row['case_id'],'configs':str(configs),'old_result':row['result'],'old_status':row['status'],'control_assertion':row.get('control_assertion'),'kind':row['kind']})
                    files.extend([Path(row['result']),*configs.glob('*.conf'),*materialized.glob('*.conf')])
                    for check in lab.get('checks',[]):files.extend(Path(p) for p in check.get('evidence',[]))
            files += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py')),*sorted((ROOT/'data/benchmark/dev').rglob('*'))]
            files=[p for p in files if p.is_file() and '__pycache__' not in str(p)]
            OUT.mkdir();save(OUT/'plan.json',{'version':ADAPTER_VERSION,'scope':'New v5 offline re-evaluation paired with byte-identical saved real lab evidence; original19verdicts unchanged; no model or lab mutation','entries':entries,'source_sha256':{str(p):sha(p) for p in files}})
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Regrade source drift: '+name)
        print('Verified saved lab provenance:',len(plan['entries']),'eligible entries; no new lab/model.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry')
        save(OUT/'started.json',{'model_calls':0,'new_lab_calls':0});rows=[]
        for entry in plan['entries']:
            directory=OUT/entry['label'];fresh=check_candidate(entry['case_id'],Path(entry['configs']),directory/'offline')
            old=read(Path(entry['old_result']));lab=next(r for r in old['reports'] if r['tool']=='lab_ping_tester');result=combine([*fresh['reports'],lab]);save(directory/'paired-result.json',result)
            bf=next(r for r in fresh['reports'] if r['tool']=='batfish_verifier');coverage=next(c for c in bf['checks'] if c['property']=='bgp_origination_coverage')
            row={**entry,'new_status':result['status'],'bf_status':bf['status'],'origin_gaps':coverage['observed'],'disagreements':[x['property_id'] for x in result['disagreements']],'result':str(directory/'paired-result.json')};rows.append(row);save(OUT/'progress.json',rows);print(entry['label'],entry['old_status'],'->',result['status'],'gaps',len(row['origin_gaps']),'disagreements',len(row['disagreements']),flush=True)
            if entry.get('control_assertion') is True and result['status']!=entry['old_status']:raise RuntimeError('Independent control verdict changed')
        save(OUT/'summary.json',{'scope':plan['scope'],'version':ADAPTER_VERSION,'records':rows,'model_calls':0,'new_lab_calls':0})


if __name__=='__main__':main()
