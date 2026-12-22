"""Public direct-peer ASN binding calibration; no model, no lab, no historical regrade."""
import argparse
from copy import deepcopy
from pathlib import Path
import re
from dev_remediation_pilot import ROOT,read,save,sha,partial_result
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.policy import check_protocols,PROTOCOL_SCOPE_VERSION


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
        (a.out/cid).mkdir(parents=True,exist_ok=True)
        public,_,topology,_=load_public(ROOT,cid,'dev')
        case=ROOT/next(e['path'] for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==cid and e['split']=='dev')
        for variant in ('reference','seeded_wrong_asn'):
            directory=a.out/'inputs'/cid/variant;directory.mkdir(parents=True)
            for config in (case/'reference').glob('*.conf'):
                text=config.read_text()
                if variant=='seeded_wrong_asn' and config.stem=='R5':
                    text,n=re.subn(r'(neighbor 10\.6\.5\.2 remote-as )65006',r'\g<1>60006',text)
                    assert n==1
                (directory/config.name).write_text(text)
            report=check_protocols(topology,{p.stem:p for p in directory.glob('*.conf')},public['specification']['allowed_protocols'],public['specification']['bgp']['asns'])
            expected='pass' if variant=='reference' else 'fail'
            save(a.out/cid/(variant+'.json'),report)
            rows.append({'case_id':cid,'variant':variant,'expected':expected,'observed':report['status'],'assertion_pass':report['status']==expected})
    for cid,parent,expected in [('dev_ebgp_prefix_01','runs/bgp-context-repair-20261117/generation','pass'),('dev_ebgp_prefix_02','runs/bgp-policy-round2-20261117/generation','fail')]:
        directory=ROOT/parent/cid/'candidate';public,_,topology,_=load_public(ROOT,cid,'dev')
        report=check_protocols(topology,{p.stem:p for p in directory.glob('*.conf')},public['specification']['allowed_protocols'],public['specification']['bgp']['asns'])
        save(a.out/cid/'saved-model-scope.json',report)
        rows.append({'case_id':cid,'variant':'saved_model','expected':expected,'observed':report['status'],'assertion_pass':report['status']==expected})
    source=ROOT/'runs/bgp-policy-round2-20261117/generation';cid='dev_ebgp_prefix_02';record=read(source/cid/'record.json');old_plan=read(source/'plan.json')
    for name in ('src/a1_intent_routing/batfish.py','src/a1_intent_routing/verifiers.py','src/a1_intent_routing/frr_diagnostics.py'):
        assert old_plan['source_sha256'][str(ROOT/name)]==sha(ROOT/name),'Cannot reuse report after verifier dependency changed: '+name
    scope=read(a.out/cid/'saved-model-scope.json')
    reports=[deepcopy(r) for r in record['evaluation']['reports'] if r['tool']!='protocol_scope']
    reports.insert(1,scope);evaluation=partial_result(reports)
    evaluation.update(reused_exact_config_reports={'source_record':str(source/cid/'record.json'),'source_sha256':sha(source/cid/'record.json'),'tools':['syntax_checker','batfish_verifier'],'reason':'Only public-peer scope checker changed; exact config and these tool sources unchanged'})
    result=a.out/cid/'combined-feedback.json';save(result,evaluation)
    manifest={'scope':'Updated public-peer ASN scope plus exact-config saved syntax/BF evidence; no new BF/lab execution. Dev continuation only.',
      'entries':{cid:{'candidate_sha256':record['candidate_sha256'],'result':str(result.resolve()),'result_sha256':sha(result)}},
      'source_sha256':{str(p):sha(p) for p in sorted((ROOT/'src').rglob('*.py'))}}
    save(a.out/'feedback-manifest.json',manifest)
    save(a.out/'summary.json',{'scope_version':PROTOCOL_SCOPE_VERSION,'controls':rows,'all_assertions_pass':all(r['assertion_pass'] for r in rows),'scope':'6 public fact/source-config controls only; not new FRR or topology lab. Earlier full lab mandatory peering checks remain required.'})
    print(rows)


if __name__=='__main__':main()
