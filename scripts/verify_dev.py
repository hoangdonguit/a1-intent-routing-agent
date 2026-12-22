"""Reproduce real syntax/lab checks without model calls. Run suite with terminal sudo."""
import argparse
from dataclasses import asdict
from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.contracts import CaseInput, CaseOracle, Topology
from a1_intent_routing.verifiers import Evidence, EnvironmentFailure, Finding, Report, syntax_checker, lab_ping_tester, diagnostic_failed
from a1_intent_routing.isolation import isolation_changes

spec=importlib.util.spec_from_file_location('project_lab',ROOT/'scripts/lab.py')
lab=importlib.util.module_from_spec(spec); spec.loader.exec_module(lab)


def load(path):
    return json.loads(path.read_text())


def inventory(evidence):
    rows=[json.loads(line) for line in evidence.run(['docker','ps','-a','--format','{{json .}}']).stdout.splitlines()]
    other={r['ID']:{k:r[k] for k in ('Names','State','Image')} for r in rows if not r['Names'].startswith('clab-a1-triangle3-')}
    own={r['ID'] for r in rows if r['Names'].startswith('clab-a1-triangle3-')}
    networks=sorted(evidence.run(['docker','network','ls','-q']).stdout.split())
    routes=json.loads(evidence.run(['ip','-j','route']).stdout)
    return dict(other=other,own=sorted(own),networks=networks,routes=routes)


def reset_candidate(configs, ospf, evidence):
    """Called only after checker pass, with frozen copies; never change source refs."""
    lab.require_root()
    session=lab.Session('verification-reset')
    before=inventory(evidence)
    hashes=lab.source_hashes()
    lab.destroy(session)
    lab.prepare(session)
    for node,path in configs.items():
        directory=lab.RUNTIME/'config'/node
        shutil.copyfile(path,directory/'frr.conf')
        text=(lab.LAB/'frr/daemons').read_text()
        if ospf:
            text=text.replace('ospfd=no','ospfd=yes')+'\nospfd_options="-A 127.0.0.1"\n'
        (directory/'daemons').write_text(text)
    manifest=load(lab.TOPO)
    for node,config in manifest['topology']['nodes'].items():
        config['binds']=[str(lab.LAB/b.split(':',1)[0])+':'+b.split(':',1)[1] for b in config['binds']]
        if node.startswith('R'):
            # Candidate FRR owns data IPs; infrastructure must not mask missing/wrong addresses.
            config['exec']=[cmd for cmd in config['exec'] if not cmd.startswith('ip address ')]
    candidate_topology=evidence.root/'candidate.clab.yml'
    candidate_topology.write_text(json.dumps(manifest,indent=2)+'\n')
    evidence.run([lab.binary(),'deploy','-t',candidate_topology,'--skip-labdir-acl','--timeout','90s','--max-workers','3'],timeout=180)
    for node in configs:
        deadline=time.monotonic()+25
        required={'mgmtd','zebra','staticd'} | ({'ospfd'} if ospf else set())
        while True:
            r=evidence.dexec(node,'vtysh','-c','show daemons',check=False)
            if r.returncode==0 and required.issubset(set(r.stdout.split())): break
            if time.monotonic()>=deadline: raise EnvironmentFailure(f'{node}: startup readiness timeout')
            time.sleep(.5)
        r=evidence.dexec(node,'vtysh','-b',check=False)
        if diagnostic_failed(r): raise EnvironmentFailure(f'{node}: checked config failed to apply; see {evidence.last}')
    lab.inspect(session,candidate_mode=True)
    after=inventory(evidence)
    isolation=isolation_changes(before,after)
    unchanged=isolation['other_resources_unchanged']
    fresh=len(after['own'])==6 and not set(before['own']).intersection(after['own'])
    original=hashes==lab.source_hashes()
    artifact=evidence.save('reset-isolation.json',dict(before=before,after=after,**isolation,
                            fresh_container_ids=fresh,source_files_unchanged=original,reset_evidence=str(session.evidence)))
    session.finish('pass' if unchanged and fresh and original else 'environment_error','verification reset isolation')
    if not unchanged or not fresh or not original:
        changed=[name for name,diff in isolation['outside_changes'].items() if any(diff.values())]
        raise EnvironmentFailure('Reset isolation check failed ('+', '.join(changed)+'): '+artifact)
    return artifact


def freeze(source,directory):
    directory.mkdir(parents=True,exist_ok=False)
    # Refuse incomplete or extra router configs before any experimental-lab mutation.
    for p in sorted(source.glob('*.conf')):
        shutil.copyfile(p,directory/p.name)
    return {p.stem:p for p in directory.glob('*.conf')}


def run_case(case_id,source,out,variant='reference',regression_only=False,syntax_only=False):
    topology=Topology.from_dict(load(ROOT/'topologies/triangle3.json'))
    case=CaseInput.from_dict(load(ROOT/f'data/dev/{case_id}.input.json'),topology)
    oracle=CaseOracle.from_dict(load(ROOT/f'data/oracles/dev/{case_id}.oracle.json'),topology)
    evidence=Evidence(out)
    configs=freeze(source,evidence.root/'configs')
    lock=load(lab.LAB/'images.lock.json')
    result={'case_id':case_id,'variant':variant,'scope':'regression_only' if regression_only else 'full_oracle',
            'coverage':['syntax'],'batfish':'not_implemented','lab_applied':False}
    syntax=syntax_checker(configs,topology,lock,Evidence(evidence.root/'syntax'))
    result['syntax']=syntax.to_dict()
    if syntax.status!='pass' or syntax_only:
        result['status']=syntax.status
    else:
        report=Report('lab_ping_tester')
        try:
            artifact=reset_candidate(configs,case.task_group=='ospf',evidence)
            result['lab_applied']=True
            report=lab_ping_tester(oracle,topology,Evidence(evidence.root/'lab'),ospf=case.task_group=='ospf',regression_only=regression_only)
            report.checks.insert(0,Finding(None,'reset_isolation',True,True,[artifact]))
        except (EnvironmentFailure,lab.LabError,OSError,ValueError) as exc:
            report.checks.append(Finding(None,'lab_environment','clean lab with complete evidence',str(exc),
                                 [evidence.last] if evidence.last else [],'environment_error'))
        result['lab']=report.to_dict(); result['status']=report.status
        if result['lab_applied']: result['coverage'].append('lab')
    evidence.save('result.json',result)
    print(case_id,variant,result['status'],str(evidence.root),flush=True)
    return result


def seeded(source,target,kind):
    shutil.copytree(source,target)
    def replace(node,a,b):
        p=target/f'{node}.conf'; text=p.read_text()
        if a not in text: raise ValueError('Seed precondition missing')
        p.write_text(text.replace(a,b))
    if kind=='syntax':
        with (target/'R1.conf').open('a') as f: f.write('\nthis-is-deliberately-invalid-frr-command\n')
    elif kind=='missing_route':
        replace('R2','ip route 192.168.1.0/24 10.0.12.1','')
    elif kind in ('wrong_path','ecmp'):
        replace('R1','ip route 192.168.2.0/24 10.0.12.2',
                ('ip route 192.168.2.0/24 10.0.12.2\n' if kind=='ecmp' else '')+'ip route 192.168.2.0/24 10.0.13.2')
        with (target/'R3.conf').open('a') as f:
            f.write('\nip route 192.168.2.0/24 10.0.23.1\nip route 192.168.1.0/24 10.0.13.1\n')
    elif kind=='regression':
        replace('R3','ip route 192.168.2.0/24 10.0.23.1','')
    return target


def suite(out):
    lab.require_root()
    entries=[]
    jobs=[('dev_static_01','reference','pass'),('dev_ospf_01','reference','pass'),
          ('dev_path_regression_01','base_regression','pass'),('dev_path_regression_01','reference','pass'),
          ('dev_static_01','syntax','fail'),('dev_static_01','missing_route','fail'),
          ('dev_static_01','wrong_path','fail'),('dev_path_regression_01','regression','fail'),
          ('dev_static_01','ecmp','environment_error')]
    for index,(cid,variant,expected) in enumerate(jobs):
        source=ROOT/'reference_configs'/cid/('base' if variant=='base_regression' else 'solution')
        if variant not in ('reference','base_regression'):
            source=seeded(source,out/f'seed-{index}-{variant}',variant)
        result=run_case(cid,source,out/f'{index:02d}-{cid}-{variant}',variant,regression_only=variant=='base_regression')
        # Negative controls are assertions about detection, not benchmark success.
        detected=result['status']==expected
        if variant=='syntax': detected &= not result['lab_applied']
        if variant=='ecmp':
            detected &= bool(result.get('lab',{}).get('unsupported'))
            detected &= any(c['property'].endswith('.ecmp') for c in result.get('lab',{}).get('checks',[]))
        if variant=='wrong_path':
            detected &= any(c['property'].endswith('.path') and c['status']=='fail' for c in result.get('lab',{}).get('checks',[]))
            detected &= all(c['status']=='pass' for c in result.get('lab',{}).get('checks',[]) if c['property'].endswith('.reachability'))
        if variant=='regression':
            detected &= any(c['property'].startswith('regression.') and c['status']=='fail' for c in result.get('lab',{}).get('checks',[]))
            detected &= all(c['status']=='pass' for c in result.get('lab',{}).get('checks',[]) if c['property'].startswith('intent.'))
        entries.append({'case_id':cid,'variant':variant,'expected':expected,'observed':result['status'],'assertion_pass':bool(detected),'result':str(out/f'{index:02d}-{cid}-{variant}'/'result.json')})
    # Leave the project at its documented neutral static base, with no seeded faults.
    clean=lab.Session('post-verification-reset'); lab.destroy(clean); lab.deploy(clean); clean.finish('pass','restored static base after suite')
    summary=dict(at=datetime.now().astimezone().isoformat(),entries=entries,all_assertions_pass=all(e['assertion_pass'] for e in entries),
                 coverage=['syntax','lab'],batfish='not_implemented',restored_static_base=str(clean.evidence))
    Evidence(out).save('suite.json',summary)
    print('Suite assertions:',summary['all_assertions_pass'], 'evidence:',out,flush=True)
    return 0 if summary['all_assertions_pass'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['syntax','case','suite'])
    parser.add_argument('--case',default='dev_static_01')
    parser.add_argument('--configs',type=Path)
    args=parser.parse_args()
    stamp=datetime.now().astimezone().strftime('%Y%m%dT%H%M%S-%f%z')
    out=ROOT/'runs/verifiers'/stamp
    out.mkdir(parents=True,exist_ok=False)
    try:
        if args.action=='suite': return suite(out)
        source=args.configs or ROOT/'reference_configs'/args.case/'solution'
        result=run_case(args.case,source,out,syntax_only=args.action=='syntax')
        return {'pass':0,'fail':1,'environment_error':2}[result['status']]
    except (EnvironmentFailure,lab.LabError,OSError,ValueError) as exc:
        Evidence(out).save('suite-error.json',{'status':'environment_error','error':str(exc)})
        print('environment_error:',exc,'evidence:',out,flush=True)
        return 2


if __name__=='__main__':
    sys.exit(main())
