"""Check explicit compiler transforms on dev controls and saved model configs, no model calls."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from dev_remediation_pilot import read,save,sha,check_candidate
from benchmark_faults import mutate
from a1_intent_routing.bgp_canonical import canonicalize,UnsupportedConfig,VERSION
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-compiler-dev-20261118'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    with acquire(ROOT):
        if a.action=='prepare':
            if OUT.exists():raise RuntimeError('Preserve compiler experiment')
            OUT.mkdir();manifest=read(ROOT/'data/benchmark/manifest.json')['entries'];entries=[];paths=[]
            for cid in ['dev_ebgp_prefix_01','dev_ebgp_prefix_02']:
                case=ROOT/next(e['path'] for e in manifest if e['split']=='dev' and e['case_id']==cid)
                fault=OUT/'source-faults'/cid;fault.parent.mkdir(exist_ok=True);target=mutate(case,read(case/'public.json'),fault)
                sources=[('reference',case/'reference'),('fault',fault),('7b-final',Path(next(x['directory'] for x in read(ROOT/'runs/model-survey-7b-repairs-20261118/summary.json')['endpoints'] if x['case_id']==cid))/'candidate'),('4b-v9',ROOT/'runs/dev-task-aware-controlled-20261118'/f'{cid}-B1-0/round-0/candidate')]
                for label,source in sources:
                    directory=OUT/cid/label;directory.mkdir(parents=True);compiled=directory/'compiled';compiled.mkdir();reports={};unsupported=None
                    for path in sorted(source.glob('*.conf')):
                        paths.append(path)
                        try:text,report=canonicalize(path.read_text())
                        except UnsupportedConfig as exc:unsupported=str(exc);break
                        (compiled/path.name).write_text(text);reports[path.name]=report
                    save(directory/'transform.json',{'compiler':VERSION,'source':str(source),'source_sha256':{p.name:sha(p) for p in source.glob('*.conf')},'reports':reports,'unsupported':unsupported})
                    paths.extend(compiled.glob('*.conf'));paths.append(directory/'transform.json');entries.append({'case_id':cid,'variant':label,'source':str(source),'configs':str(compiled),'unsupported':unsupported,'target':target if label=='fault' else None})
            paths += [Path(__file__).resolve(),*sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py'))]
            save(OUT/'plan.json',{'scope':'8offline dev controls/model transformations, raw outputs unchanged; compiler preserves literal command multiset, does not solve policy; no lab/fullpass claim','version':VERSION,'entries':entries,'source_sha256':{str(p):sha(p) for p in paths}})
        plan=read(OUT/'plan.json')
        for name,digest in plan['source_sha256'].items():
            if sha(name)!=digest:raise RuntimeError('Frozen compiler probe changed: '+name)
        print('Verified8compiled dev inputs; raw configs and previous scores unchanged.',flush=True)
        if a.action!='run':return
        if (OUT/'started.json').exists():raise RuntimeError('No retry')
        save(OUT/'started.json',{'model_calls':0});rows=[]
        for entry in plan['entries']:
            if entry['unsupported']:
                row={**entry,'status':'unsupported_compiler'}
            else:
                result=check_candidate(entry['case_id'],Path(entry['configs']),OUT/entry['case_id']/entry['variant']/'verification');tools={r['tool']:r['status'] for r in result['reports']}
                row={**entry,'status':result['status'],'gate':result.get('gate'),'tool_statuses':tools}
                if entry['variant']=='reference':row['control_assertion']=all(tools.get(t)=='pass' for t in ['syntax_checker','protocol_scope','batfish_verifier'])
                if entry['variant']=='fault':
                    target=entry['target'];row['control_assertion']=result['status']=='fail' and any(x.get('property')==target['property'] and x.get('status')=='fail' for r in result['reports'] for x in r.get('checks',[]))
            rows.append(row);save(OUT/'progress.json',rows);print(entry['case_id'],entry['variant'],row['status'],row.get('tool_statuses'),row.get('control_assertion'),flush=True)
            if row.get('control_assertion') is False:raise RuntimeError('Compiler changed independent control verdict')
        save(OUT/'summary.json',{'scope':plan['scope'],'records':rows,'model_calls':0,'lab_applied':False})


if __name__=='__main__':main()
