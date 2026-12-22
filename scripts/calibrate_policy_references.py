"""Calibrate loaded route-map-reference gate with real isolated FRR; no model/lab reset."""
import argparse
import json
from pathlib import Path
import re

from dev_remediation_pilot import ROOT, read, save, sha
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.verifiers import Evidence, syntax_checker, SYNTAX_CHECKER_VERSION
from a1_intent_routing.batfish import verify, ADAPTER_VERSION
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire

VARIANTS=('reference_before','reference_after','undefined_import','undefined_export','undefined_both','saved_v8')


def modified(text, variant):
    pattern=r'^route-map[^\n]+\n.*?^exit\s*\n'
    blocks=re.findall(pattern,text,re.M|re.S)
    if not blocks:
        raise ValueError('Reference has no route-map definitions')
    if variant=='reference_after':
        return re.sub(pattern,'',text,flags=re.M|re.S)+'\n'+''.join(blocks)
    names={'undefined_import':{'IMPORT'},'undefined_export':{'EXPORT'},'undefined_both':{'IMPORT','EXPORT'}}.get(variant,set())
    return re.sub(pattern,lambda m:'' if m.group().split()[1] in names else m.group(),text,flags=re.M|re.S)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with acquire(ROOT):
        a.out.mkdir(parents=True,exist_ok=False)
        entries=[]
        for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
            public,_,topology,_=load_public(ROOT,cid,'dev')
            case=ROOT/next(e['path'] for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==cid and e['split']=='dev')
            for variant in VARIANTS:
                directory=a.out/'inputs'/cid/variant;directory.mkdir(parents=True)
                source=(ROOT/'runs/dev-bgp-host-lans-v8-20261117'/cid/'candidate' if variant=='saved_v8' else case/'reference')
                for config in sorted(source.glob('*.conf')):
                    text=config.read_text()
                    (directory/config.name).write_text(text if variant=='saved_v8' else modified(text,variant))
                entries.append({'case_id':cid,'variant':variant,'configs':str(directory.resolve()),'expected_syntax':'pass' if variant.startswith('reference') else 'fail'})
        old_plan=ROOT/'runs/bgp-host-lans-v8-lab-20261117/plan.json'
        save(a.out/'plan.json',{'syntax_version':SYNTAX_CHECKER_VERSION,'batfish_version':ADAPTER_VERSION,
            'scope':'12 real isolated FRR controls; 6 direct BF checks. No new model or topology lab. Saved full lab disagreement retained.',
            'before_source_plan':str(old_plan),'before_source_plan_sha256':sha(old_plan),
            'entries':entries,'source_sha256':{str(p):sha(p) for p in [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py'))]},
            'input_sha256':{str(p):sha(p) for p in sorted((a.out/'inputs').rglob('*.conf'))}})
        rows=[];failure=None
        try:
            require_batfish(ROOT,a.out/'batfish-readiness')
            for entry in entries:
                cid=entry['case_id'];variant=entry['variant'];out=a.out/'checks'/cid/variant;out.mkdir(parents=True)
                public,_,topology,_=load_public(ROOT,cid,'dev')
                case=ROOT/next(e['path'] for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==cid and e['split']=='dev')
                configs={p.stem:p for p in Path(entry['configs']).glob('*.conf')}
                syntax=syntax_checker(configs,topology,read(ROOT/'labs/triangle3/images.lock.json'),Evidence(out/'syntax')).to_dict()
                save(out/'syntax.json',syntax)
                row=dict(entry,syntax_status=syntax['status'],assertion_pass=syntax['status']==entry['expected_syntax'],
                         missing_reference_checks=sum(c['property']=='bgp_policy_references' and c['status']=='fail' for c in syntax['checks']))
                if variant in ('reference_before','undefined_both','saved_v8'):
                    raw=read(case/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
                    bf=verify(topology,oracle,configs,out/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
                    save(out/'batfish.json',bf);row['batfish_status']=bf['status']
                    row['batfish_assertion_pass']=bf['status']==('pass' if variant=='reference_before' else 'environment_error')
                rows.append(row);save(a.out/'progress.json',rows);print(row,flush=True)
        except Exception as exc:
            failure=f'{type(exc).__name__}: {exc}';raise
        finally:
            save(a.out/'summary.json',{'syntax_version':SYNTAX_CHECKER_VERSION,'batfish_version':ADAPTER_VERSION,
                'planned':12,'completed':len(rows),'first_error':failure,'all_assertions_pass':len(rows)==12 and all(r['assertion_pass'] and r.get('batfish_assertion_pass',True) for r in rows),
                'scope':'real isolated FRR and direct BF; no new full-lab controls, no model generation; archived lab disagreement unchanged','records':rows})


if __name__=='__main__':
    main()
