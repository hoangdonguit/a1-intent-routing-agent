"""Read-only lexical impact inventory; never changes historical verdicts or runs tools."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.frr_diagnostics import unresolved_bgp_route_maps


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if args.out.exists():parser.error('Output exists; preserve previous inventory')
    reports=[]
    for name in ('evaluation-official-vietnamese-power-continuation-01','evaluation-official-structured-continuation-02'):
        source=ROOT/'runs'/name/'results.json';trials=json.loads(source.read_text());checked=0;absent=0;affected=[]
        for trial in trials:
            for path in trial.get('rounds',[]):
                record=Path(path);directory=record.parent/'candidate';configs=sorted(directory.glob('*.conf'))
                if not configs:absent+=1;continue
                checked+=1;missing={p.name:unresolved_bgp_route_maps(p.read_text()) for p in configs}
                missing={k:v for k,v in missing.items() if v}
                if missing:
                    r=json.loads(record.read_text())
                    affected.append({'case_id':trial['case_id'],'method':trial['method'],'repeat':trial['repeat'],
                        'repair_index':r['repair_index'],'old_trial_status':trial['status'],'old_round_status':r['evaluation']['status'],
                        'record':str(record),'undefined_references':missing,
                        'candidate_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in configs}})
        report={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                'materialized_rounds_scanned':checked,'rounds_without_candidate':absent,'affected_rounds':len(affected),
                'affected_trials':len({(r['case_id'],r['method'],r['repeat']) for r in affected}),
                'affected_old_pass_trials':len({(r['case_id'],r['method'],r['repeat']) for r in affected if r['old_trial_status']=='pass'}),
                'records':affected};reports.append(report)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps({'scope':'Lexical source-config inventory only, no new verdicts. Final syntax gate uses actual loaded FRR running-config; old results remain immutable. No inference about ungenerated rounds or B0 unsupported trials.','sources':reports},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps([{k:v for k,v in r.items() if k!='records'} for r in reports]))


if __name__=='__main__':main()
