"""Preregistered small replay of saved official candidates and controls. No Qwen.
Prepare: --prepare-only --out NEW. Execute: --plan PREP/plan.json --out NEW.
All original summaries remain immutable; full evaluator is unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from benchmark_evaluator import ROOT, evaluate, v
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.run_lock import acquire
from replay_dev_env_audit import check_other_runners, code_hashes, external_inventory

PRIMARY = ROOT/'runs/evaluation-official-structured-continuation-02'
SELECTION = ('evaluation_ebgp_prefix_04-A2-2', 'evaluation_path_regression_01-B0-0',
             'evaluation_path_regression_04-A2-0', 'evaluation_path_regression_06-B1-2')


def read(path):
    return json.loads(Path(path).read_text())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def hashes(path):
    return {p.name:sha(p) for p in sorted(Path(path).glob('*.conf'))}


def inputs():
    rows=[]
    for cid in ('evaluation_ebgp_prefix_04','evaluation_path_regression_01'):
        for kind in ('reference','fault'):
            source = ROOT/f'data/benchmark/evaluation/{cid}/reference' if kind=='reference' else ROOT/f'runs/evaluation-controls-official-01/faults/{cid}/candidate'
            target=next(x['target'] for x in read(ROOT/'runs/evaluation-controls-official-01/faults/summary.json')['entries'] if x['case_id']==cid) if kind=='fault' else None
            rows.append({'label':kind+'-'+cid,'kind':kind,'case_id':cid,'source':str(source),'hashes':hashes(source),'expected_status':'pass' if kind=='reference' else 'fail','target':target})
    for name in SELECTION:
        directory=(PRIMARY/name).resolve();summary=read(directory/'summary.json')
        record=read(summary['rounds'][-1]) if summary.get('rounds') else {'evaluation':summary['evaluation']}
        source=Path(summary['rounds'][-1]).parent/'candidate' if summary.get('rounds') else directory/'candidate'
        evaluation=record['evaluation'];reports={r['tool']:r for r in evaluation['reports']}
        assert summary['status']=='environment_error' and reports['syntax_checker']['status']=='pass'
        assert any('Connection refused' in str(c['observed']) for c in reports['batfish_verifier']['checks'])
        rows.append({'label':name,'kind':'candidate','case_id':summary['case_id'],'source':str(source),'hashes':hashes(source),
            'parent_summary':str(directory/'summary.json'),'parent_record':summary['rounds'][-1] if summary.get('rounds') else str(directory/'summary.json'),
            'parent_status':'environment_error','repair_index':summary.get('repair_count'),
            'expected_lab_status':reports['lab_ping_tester']['status'],
            'expected_status':'pass' if reports['lab_ping_tester']['status']=='pass' else 'environment_error' if name=='evaluation_ebgp_prefix_04-A2-2' else 'fail',
            'expected_batfish_status':'environment_error' if name=='evaluation_ebgp_prefix_04-A2-2' else reports['lab_ping_tester']['status'],
            'expectation_evidence':str(ROOT/'runs/evaluation-evaluator-batfish-replay-20261112-01'/name/'report.json'),
            'note':'Selection fixed before Batfish-only replay. Full-lab expectation updated before live replay: eBGP04 has a newly exposed parseWarning; preserve environment_error, not a grader override'})
    assert len(rows)==8 and all(r['hashes'] for r in rows)
    return rows


def protected():
    paths=[PRIMARY/'manifest.json',PRIMARY/'results.json',PRIMARY/'restore.json',ROOT/'.git/index']
    for name in SELECTION:
        d=(PRIMARY/name).resolve();paths.append(d/'summary.json');r=read(d/'summary.json');paths += [Path(p) for p in r.get('rounds',[])]
    paths += list((ROOT/'configs').glob('*.json'))+list((ROOT/'prompts').glob('*'))
    paths += [p for p in (ROOT/'data/benchmark').rglob('*') if p.is_file()]
    return {str(p):sha(p) for p in paths if p.is_file()}


def assertion(item, result):
    reports={r['tool']:r for r in result.get('reports',[])}
    ok=result.get('status')==item['expected_status'] and reports.get('syntax_checker',{}).get('status')=='pass'
    ok &= reports.get('lab_ping_tester',{}).get('status') in ('pass','fail')
    expected_bf=item.get('expected_batfish_status')
    ok &= reports.get('batfish_verifier',{}).get('status')==expected_bf if expected_bf else reports.get('batfish_verifier',{}).get('status') in ('pass','fail')
    if expected_bf=='environment_error':
        bf=reports.get('batfish_verifier',{})
        ok &= any(c['property']=='parse_warnings' and c['status']=='environment_error' for c in bf.get('checks',[]))
        ok &= not any(c['property']=='batfish_environment' for c in bf.get('checks',[]))
    detail={'expected_status':item['expected_status'],'actual_status':result.get('status'),'tool_statuses':{k:r['status'] for k,r in reports.items()}}
    if item['kind']=='candidate':
        ok &= reports.get('lab_ping_tester',{}).get('status')==item['expected_lab_status']
    if item['kind']=='fault':
        target=item['target'];matches={}
        for tool in ('lab_ping_tester','batfish_verifier'):
            matches[tool]=[c for c in reports.get(tool,{}).get('checks',[]) if (c.get('property_id')==target['property'] or c['property']==target['property']) and (target['device'] is None or c.get('device')==target['device']) and c['status']=='fail']
        ok &= all(matches.values());detail['target_failures']=matches
    detail['assertion_pass']=bool(ok);return detail


def execute(plan, out):
    rows=[];restore=[];error=None;mutated=False
    before=external_inventory();save(out/'inventory-before.json',before)
    try:
        require_batfish(ROOT,out/'root-readiness')
        for item in plan['inputs']:
            if hashes(item['source'])!=item['hashes']:raise RuntimeError('Candidate bytes changed: '+item['label'])
            print('REPLAY',item['label'],flush=True);mutated=True
            directory=out/item['label']
            command=[sys.executable,str(ROOT/'scripts/benchmark_evaluator.py'),'--case',item['case_id'],'--split','evaluation','--configs',item['source'],'--out',str(directory)]
            with (out/(item['label']+'.log')).open('w') as log:
                proc=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=900)
            result=read(directory/'result.json')
            expected_exit={'pass':0,'fail':1,'environment_error':2}[item['expected_status']]
            if proc.returncode!=expected_exit:raise RuntimeError('Unexpected evaluator exit '+str(proc.returncode)+' for '+item['label'])
            row={'label':item['label'],'kind':item['kind'],'result':str(directory/'result.json'),**assertion(item,result)}
            rows.append(row);save(out/'partial-results.json',rows)
            if not row['assertion_pass']:raise RuntimeError('First failed replay assertion: '+item['label'])
    except Exception as exc:error=f'{type(exc).__name__}: {exc}'
    finally:
        if mutated:
            for script,action,label in [('six_lab.py','destroy','six-destroy'),('lab.py','reset','triangle-reset')]:
                try:
                    r=subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],capture_output=True,text=True,timeout=600)
                    row={'label':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'lifecycle_summary':None}
                    for line in r.stdout.splitlines():
                        if line.startswith('Evidence: '):
                            d=Path(line.removeprefix('Evidence: '));d=d if d.is_absolute() else ROOT/d
                            row['lifecycle_summary']=str(d/'summary.json');row['deep_status']=read(d/'summary.json')['status']
                    restore.append(row)
                except Exception as exc:restore.append({'label':label,'error':str(exc),'exit_code':None})
        integrity={'protected_unchanged':protected()==plan['protected'],'code_unchanged':code_hashes()==plan['code_hashes'],
                   'candidate_bytes_unchanged':all(hashes(x['source'])==x['hashes'] for x in plan['inputs'])}
        try:
            after=external_inventory();save(out/'inventory-after.json',after);integrity['other_resources_unchanged']=before==after
        except Exception as exc:integrity['other_resources_unchanged']=False;integrity['inventory_error']=str(exc)
        passed=not error and len(rows)==8 and all(r['assertion_pass'] for r in rows) and len(restore)==2 and all(r.get('exit_code')==0 and r.get('deep_status')=='pass' for r in restore) and all(v is True for v in integrity.values())
        summary={'status':'pass' if passed else 'blocked','first_error':error,'results':rows,'restore':restore,'integrity':integrity,
            'scope':'4 fixed saved candidate rounds + 2 reference + 2 faults; expected coverage env for eBGP04 is retained; assertion pass is not all-candidate pass; no Qwen or inferred repairs'}
        save(out/'summary.json',summary);print('SUMMARY',str(out/'summary.json'),summary['status'],flush=True)
    return 0 if passed else 2


def batfish_only(out):
    from a1_intent_routing.benchmark import load_public
    from a1_intent_routing.contracts import CaseOracle
    from a1_intent_routing.batfish import verify
    data=inputs()
    for cid, rnd in [('evaluation_static_05',2),('evaluation_ebgp_prefix_01',1),('evaluation_ebgp_prefix_03',1)]:
        name=f'{cid}-A2-0';source=(PRIMARY/name).resolve()/f'round-{rnd}/candidate'
        data.append({'label':'diagnostic-'+name,'kind':'diagnostic','case_id':cid,'source':str(source),'hashes':hashes(source),'repair_index':rnd})
    out.mkdir(parents=True,exist_ok=False)
    save(out/'plan.json',{'inputs':data,'scope':'Batfish only; no lab; candidate selection fixed before query; not full replay'})
    rows=[]
    for item in data:
        assert hashes(item['source'])==item['hashes']
        public,_,topology,_=load_public(ROOT,item['case_id'],'evaluation')
        raw=read(ROOT/f"data/benchmark/evaluation/{item['case_id']}/oracle.json")
        oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
        result=verify(topology,oracle,{p.stem:p for p in Path(item['source']).glob('*.conf')},out/item['label'],public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
        row={'label':item['label'],'kind':item['kind'],'status':result['status'],'report':str(out/item['label']/'report.json'),
             'transport_error':any(c['property']=='batfish_environment' for c in result['checks'])}
        if item['kind'] in ('reference','fault'):
            row['assertion_pass']=result['status']==item['expected_status']
            if item['kind']=='fault':
                target=item['target'];row['assertion_pass'] &= any((c.get('property_id')==target['property'] or c['property']==target['property']) and (target['device'] is None or c.get('device')==target['device']) and c['status']=='fail' for c in result['checks'])
        rows.append(row);save(out/'partial-results.json',rows);print(item['label'],result['status'],flush=True)
    save(out/'summary.json',{'status':'pass' if all(not r['transport_error'] and r.get('assertion_pass',True) for r in rows) else 'blocked',
        'scope':'Batfish connectivity/control assertions only; lab replay NOT_RUN; diagnostic coverage env retained','results':rows})
    return 0 if all(not r['transport_error'] and r.get('assertion_pass',True) for r in rows) else 2


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare-only',action='store_true');p.add_argument('--batfish-only',action='store_true');p.add_argument('--plan',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if sum((a.prepare_only,a.batfish_only,bool(a.plan)))!=1:p.error('Choose prepare-only, batfish-only or plan')
    out=a.out.resolve()
    if out.exists():p.error('New output ID required; no overwrite/resume')
    with acquire(ROOT):
        check_other_runners()
        if a.batfish_only:return batfish_only(out)
        if a.prepare_only:
            out.mkdir(parents=True);require_batfish(ROOT,out/'readiness')
            plan={'inputs':inputs(),'interpreter':sys.executable,'protected':protected(),'code_hashes':code_hashes(),
                  'primary_results_sha256':sha(PRIMARY/'results.json'),'scope':'saved candidate regrade only; no model; reference/fault before candidates'}
            save(out/'plan.json',plan);save(out/'summary.json',{'status':'prepared','full_lab_replay':'not_run','root_context':'not_verified','plan':str(out/'plan.json')});return 0
        plan=read(a.plan)
        if plan['inputs']!=inputs() or plan['protected']!=protected() or plan['code_hashes']!=code_hashes() or sys.executable!=plan['interpreter']:
            p.error('Prepared source/input/index/interpreter changed; make a new plan')
        v.lab.require_root();out.mkdir(parents=True);save(out/'plan.json',plan)
        return execute(plan,out)


if __name__=='__main__':sys.exit(main())
