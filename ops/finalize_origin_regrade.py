"""Pair v5 offline reports with saved lab using the official prefix property IDs."""
from copy import deepcopy
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from dev_remediation_pilot import read,save,sha
from a1_intent_routing.evaluation import combine
SOURCE=ROOT/'runs/bgp-origin-v5-regrade-20261118'
OUT=ROOT/'runs/bgp-origin-v5-paired-20261118'


def pair_reports(reports,lab):
    selected=deepcopy([*reports,lab])
    # Same operation as benchmark_evaluator.evaluate; traffic IDs already exist.
    for report in selected:
        for check in report.get('checks',[]):
            if check['property'].startswith('prefix:'):
                expected=str(check['device'])+':'+check['property']
                if check.get('property_id',expected)!=expected:raise RuntimeError('Conflicting property scope')
                check['property_id']=expected
    return combine(selected)


def main():
    if OUT.exists():raise RuntimeError('Preserve existing paired results')
    summary=read(SOURCE/'summary.json');plan=read(SOURCE/'plan.json')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Regrade provenance drift: '+name)
    OUT.mkdir();rows=[];hashes={}
    for entry in summary['records']:
        old=read(Path(entry['old_result']));lab=next(r for r in old['reports'] if r['tool']=='lab_ping_tester');offline=SOURCE/entry['label']/'offline/result.json';fresh=read(offline)
        paired=pair_reports(fresh['reports'],lab);directory=OUT/entry['label'];directory.mkdir();save(directory/'result.json',paired)
        row={**entry,'new_status':paired['status'],'disagreements':[d['property_id'] for d in paired['disagreements']],'result':str(directory/'result.json')};rows.append(row)
        for p in [Path(entry['old_result']),offline,directory/'result.json']:hashes[str(p)]=sha(p)
    for p in [SOURCE/'summary.json',SOURCE/'plan.json',Path(__file__).resolve()]:hashes[str(p)]=sha(p)
    save(OUT/'summary.json',{'version':summary['version'],'scope':summary['scope'],'pairing':'Official prefix property IDs restored; earlier utility pairing lacked prefix IDs, never used as an official score. Raw regrade reports retained.',
         'records':rows,'model_calls':0,'new_lab_calls':0,'source_sha256':hashes})
    print('Paired',len(rows),'entries; full prefix/traffic disagreements preserved')
    for row in rows:
        if row['disagreements']:print(row['label'],row['disagreements'])


if __name__=='__main__':main()
