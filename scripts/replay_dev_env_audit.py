"""Replay six frozen v2-03 dev candidates and controls; never imports/calls a model.

Prepare without sudo; run the prepared plan in a new directory with terminal sudo.
All intent grading delegates to benchmark_evaluator.py, always with split=dev.
"""
import argparse
import hashlib
import json
import os
import shlex
from pathlib import Path
import subprocess
import sys

from benchmark_evaluator import ROOT, v
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import Evidence, syntax_checker

HISTORY = ROOT / 'runs/dev-acceptance-v2-03'
AUDIT = ROOT / 'runs/dev-env-audit-v2-03-20261111/audit.json'
CASES = ('dev_ospf_01', 'dev_ebgp_prefix_01', 'dev_ebgp_prefix_02')
IDENTITIES = {
    ('structured', 'dev_ebgp_prefix_01', 'A1', 0),
    ('structured', 'dev_ebgp_prefix_01', 'A2', 0),
    ('vietnamese', 'dev_ospf_01', 'A2', 1),
    ('vietnamese', 'dev_ebgp_prefix_01', 'A2', 1),
    ('vietnamese', 'dev_ebgp_prefix_02', 'A1', 2),
    ('vietnamese', 'dev_ebgp_prefix_02', 'A2', 1),
}


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def config_hashes(path):
    return {p.name: sha(p) for p in sorted(Path(path).glob('*.conf'))}


def index_hash():
    return sha(ROOT / '.git/index')


def protected_hashes():
    paths = []
    for folder in (HISTORY, ROOT/'runs/dev-env-audit-v2-03-20261111', ROOT/'prompts', ROOT/'configs', ROOT/'data/benchmark/dev'):
        paths.extend(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in str(p))
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def code_hashes():
    paths = [p for folder in ('scripts', 'src') for p in (ROOT/folder).rglob('*.py')]
    paths += [p for folder in ('labs', 'topologies', 'schemas') for p in (ROOT/folder).rglob('*')
              if p.is_file() and p.suffix in ('.json', '.yml', '.sh')
              and not any(part.startswith('clab-') for part in p.relative_to(ROOT/folder).parts)]
    paths += [ROOT/'labs/triangle3/frr/daemons']
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def inputs():
    audit = read(AUDIT)
    identities = {(t['input_mode'], t['case_id'], t['method'], t['round']) for t in audit['trials']}
    if identities != IDENTITIES or len(audit['trials']) != 6:
        raise ValueError('Expected exactly the six audited v2-03 trial/round identities')
    rows = []
    for t in audit['trials']:
        mode, cid, method, rnd = t['input_mode'], t['case_id'], t['method'], t['round']
        source = HISTORY/f'{mode}-pilot'/f'{cid}-{method}-0'/f'round-{rnd}'/'candidate'
        if t['repeat'] != 0 or (ROOT/t['candidate']).resolve() != source.resolve():
            raise ValueError('Candidate identity/path mismatch')
        hashes = config_hashes(source)
        if not hashes or hashes != t['candidate_sha256'] or hashes != config_hashes(source.parent/'evaluation/configs'):
            raise ValueError('Original candidate hash mismatch: '+str(source))
        public, _, topology, _ = load_public(ROOT, cid, 'dev')
        if set(hashes) != {n.name+'.conf' for n in topology.nodes if n.kind == 'router'}:
            raise ValueError('Incomplete/extra router set: '+str(source))
        if read(source.parent/'record.json')['evaluation']['status'] != 'environment_error':
            raise ValueError('Historical round no longer matches audited error')
        rows.append({'label':f'{mode}-{cid}-{method}-r{rnd}', 'kind':'activation' if mode=='structured' else 'gate',
                     'case_id':cid, 'source':str(source), 'hashes':hashes,
                     'diagnostic':'OSPF is not running in instance mode' if 'ospf' in cid else 'Can not configure the local system as neighbor'})
    faults = {r['case_id']:r for r in read(HISTORY/'faults/summary.json')['entries']}
    manifest = read(ROOT/'data/benchmark/manifest.json')['entries']
    for cid in CASES:
        entry = next(e for e in manifest if e['split']=='dev' and e['case_id']==cid)
        directory = ROOT/entry['path']
        public, _, topology, _ = load_public(ROOT, cid, 'dev')
        raw = read(directory/'oracle.json')
        CaseOracle.from_dict({k:x for k,x in raw.items() if k!='prefix_checks'}, topology)
        for kind, source in [('reference', directory/'reference'), ('fault', HISTORY/'faults'/cid/'candidate')]:
            hashes = config_hashes(source)
            if set(hashes) != {n.name+'.conf' for n in topology.nodes if n.kind=='router'}:
                raise ValueError('Incomplete controls: '+str(source))
            if kind=='fault' and hashes != config_hashes(HISTORY/'faults'/cid/'evaluation/configs'):
                raise ValueError('Saved fault differs from historical evaluator input')
            rows.append({'label':kind+'-'+cid,'kind':kind,'case_id':cid,'source':str(source),'hashes':hashes,
                         'target':faults[cid]['target'] if kind=='fault' else None})
    return rows


def assert_result(item, result, directory):
    """Assert properties as well as overall status; no environment-error override."""
    reports = {r['tool']:r for r in result.get('reports', [])}
    kind = item['kind']
    expected = 'pass' if kind=='reference' else 'fail'
    ok = result.get('status') == expected
    details = {'expected_status':expected, 'actual_status':result.get('status')}
    if kind=='gate':
        matches = [c for c in reports.get('syntax_checker',{}).get('checks',[])
                   if c['property']=='daemon_load' and c['status']=='fail'
                   and item['diagnostic'] in json.dumps(c['observed'])]
        no_deploy = not any((directory/p).exists() for p in ('lab','reset','lifecycle','batfish','reset-isolation.json'))
        ok &= result.get('gate')=='syntax' and bool(matches) and no_deploy
        details.update(gate=result.get('gate'), diagnostic_checks=matches, no_candidate_lab_deploy=no_deploy)
    else:
        ok &= all(reports.get(tool,{}).get('status') in ('pass','fail')
                  for tool in ('syntax_checker','lab_ping_tester','batfish_verifier'))
        ok &= reports.get('syntax_checker',{}).get('status')=='pass'
        if kind=='activation':
            matches = [c for c in reports.get('lab_ping_tester',{}).get('checks',[])
                       if c['property']=='bgp_ipv4_activation' and c['status']=='fail' and c.get('evidence')]
            isolation = read(directory/'reset-isolation.json') if (directory/'reset-isolation.json').exists() else {}
            ok &= len({c['device'] for c in matches})==6 and isolation.get('fresh_container_ids') is True and isolation.get('other_resources_unchanged') is True
            details.update(activation_checks=matches, reset_isolation=isolation)
        elif kind=='fault':
            target = item['target']; matches = {}
            for tool in ('lab_ping_tester','batfish_verifier'):
                prop = target['property'].replace('ospf_interface:', 'ospf_interface.') if tool=='lab_ping_tester' else target['property']
                matches[tool] = [c for c in reports.get(tool,{}).get('checks',[]) if c['property']==prop
                                 and (target['device'] is None or c['device']==target['device']) and c['status']=='fail']
            ok &= all(matches.values())
            details['targeted_failures'] = matches
    return {'assertion_pass':bool(ok), **details}


def external_inventory():
    rows = [json.loads(s) for s in subprocess.check_output(['docker','ps','-a','--format','{{json .}}'],text=True,timeout=20).splitlines()]
    return {'containers':{r['ID']:{k:r[k] for k in ('Names','State','Image')} for r in rows
                          if not r['Names'].startswith(('clab-a1-triangle3-','clab-a1-sixrouter-'))},
            'networks':subprocess.check_output(['docker','network','ls','-q'],text=True,timeout=20).split(),
            'routes':json.loads(subprocess.check_output(['ip','-j','route'],text=True,timeout=20))}


def command(argv, out, timeout=600):
    evidence = Evidence(out)
    result = evidence.run(argv, timeout=timeout, check=False)
    print('command exit', result.returncode, evidence.last, flush=True)
    return {'exit_code':result.returncode,'evidence':evidence.last,'stdout':result.stdout,'stderr':result.stderr}


def execute(plan, out):
    rows = []; lifecycle = []; restore = []; error = None; mutated = False
    before = external_inventory(); save(out/'inventory-before.json', before)
    def stage(item, label=None):
        label = label or item['label']; directory = out/label
        row = command([sys.executable,str(ROOT/'scripts/benchmark_evaluator.py'),'--case',item['case_id'],
                       '--split','dev','--configs',item['source'],'--out',str(directory)],out/(label+'-command'),timeout=900)
        result = read(directory/'result.json') if (directory/'result.json').exists() else {}
        row.update(label=label,case_id=item['case_id'],kind=item['kind'],result=str(directory/'result.json'),
                   **assert_result(item,result,directory))
        row['assertion_pass'] &= row['exit_code']==(0 if item['kind']=='reference' else 1)
        rows.append(row);save(out/'partial-results.json', rows)
        if not row['assertion_pass']:raise RuntimeError('First failed assertion: '+label+'; see '+row['result'])
    try:
        # Reject four incompatible candidates without touching project labs.
        for item in plan['inputs']:
            if item['kind']=='gate':stage(item)
        mutated = True
        r = command([sys.executable,str(ROOT/'scripts/lab.py'),'destroy'],out/'lifecycle/stop-triangle')
        lifecycle.append(r)
        if r['exit_code']:raise RuntimeError('First lifecycle failure: stop triangle')
        reference = next(i for i in plan['inputs'] if i['label']=='reference-dev_ebgp_prefix_01')
        # Two independent project-runner resets with a valid reference, never a gated candidate.
        previous_ids = None
        for index in (1,2):
            r = command([sys.executable,str(ROOT/'scripts/six_lab.py'),'reset','--configs',reference['source']],out/f'lifecycle/six-reset-{index}')
            lifecycle.append(r)
            if r['exit_code']:raise RuntimeError('First lifecycle failure: six-reset-'+str(index))
            ids = subprocess.check_output(['docker','ps','-a','--filter','label=containerlab=a1-sixrouter','--format','{{.ID}}'],text=True,timeout=20).split()
            fresh = len(ids)==9 and (previous_ids is None or not set(ids).intersection(previous_ids))
            save(out/f'lifecycle/six-reset-{index}/isolation.json',{'ids':ids,'previous_ids':previous_ids,'fresh':fresh})
            if not fresh:raise RuntimeError('Sixrouter reset freshness failed')
            previous_ids=ids
        stage(reference,'reference-after-independent-reset')
        for item in plan['inputs']:
            if item['kind']=='activation':
                stage(item)
                stage(reference,'reference-after-'+item['label'])
        for item in plan['inputs']:
            if item['kind']=='reference' and item['case_id']!='dev_ebgp_prefix_01':stage(item)
        for item in plan['inputs']:
            if item['kind']=='fault':stage(item)
    except Exception as exc:
        error = str(exc)
    finally:
        # Always attempt both restore operations after any project lab mutation.
        if mutated:
            for label, script, action in [('six-destroy','six_lab.py','destroy'),('triangle-reset','lab.py','reset')]:
                try:restore.append({'label':label,**command([sys.executable,str(ROOT/'scripts'/script),action],out/'restore'/label)})
                except Exception as exc:restore.append({'label':label,'exit_code':None,'error':str(exc)})
        integrity = {'protected_unchanged':protected_hashes()==plan['protected_hashes'],
                     'index_unchanged':index_hash()==plan['index_sha256'],'code_unchanged':code_hashes()==plan['code_hashes']}
        try:
            after=external_inventory();save(out/'inventory-after.json',after);integrity['other_resources_unchanged']=before==after
        except Exception as exc:integrity['other_resources_unchanged']=False;integrity['inventory_error']=str(exc)
        passed = error is None and len(rows)==14 and all(r['assertion_pass'] for r in rows) and len(restore)==2 and all(r['exit_code']==0 for r in restore) and all(integrity.values())
        summary={'status':'pass' if passed else 'blocked','first_error':error,'intent_results':rows,'lifecycle_commands':lifecycle,
                 'restore':restore,'integrity':integrity,'scope':'six saved dev candidates; five reference checks; three saved targeted faults; no model/evaluation',
                 'lifecycle_evidence':'lifecycle and restore command logs + linked project Session evidence; infrastructure only',
                 'intent_evidence':'each evaluator result.json: syntax, lab packet capture/RIB/BGP/OSPF and Batfish; gate candidates do not deploy'}
        save(out/'summary.json',summary)
        print('SUMMARY',out/'summary.json',summary['status'],flush=True)
    return 0 if passed else 2


def check_dependencies(out):
    record = command([sys.executable,'-c',
        'from pybatfish.client.session import Session; print(Session(host="127.0.0.1").get_component_versions())'],
        out/'batfish-version',timeout=30)
    if record['exit_code']:raise RuntimeError('Batfish version endpoint unavailable; see '+record['evidence'])
    info = json.loads(subprocess.check_output(['docker','inspect','a1-batfish'],text=True,timeout=20))[0]
    if info['Config']['Image']!=read(ROOT/'configs/batfish.json')['image'] or not info['State']['Running']:
        raise RuntimeError('Batfish pinned container missing/not running')
    for lab in ('triangle3','sixrouter'):
        lock=read(ROOT/'labs'/lab/'images.lock.json')
        binary=ROOT/f"runs/tools/containerlab-{lock['containerlab']['version']}/containerlab"
        if sha(binary)!=lock['containerlab']['binary_sha256']:raise RuntimeError('Containerlab binary hash mismatch')
        for item in lock['images'].values():
            actual=json.loads(subprocess.check_output(['docker','image','inspect',item['reference']],text=True,timeout=20))[0]
            if actual['Id']!=item['image_id']:raise RuntimeError('Pinned lab image ID mismatch')
    save(out/'dependencies.json',{'status':'pass','batfish_version':record,'lab_images_and_binary':'pinned IDs/hashes verified'})


def check_other_runners():
    names = {'dev_acceptance.py','run_benchmark.py','experiment.py','benchmark_lab.py',
             'benchmark_faults.py','benchmark_evaluator.py','six_lab.py','lab.py','verify_dev.py',
             'replay_dev_env_audit.py'}
    output = subprocess.check_output(['ps','-eo','pid,args'],text=True,timeout=20)
    found = []
    for line in output.splitlines()[1:]:
        words = line.strip().split(None,1)
        if len(words)!=2 or int(words[0])==os.getpid():continue
        args = shlex.split(words[1])
        if not args or not Path(args[0]).name.startswith('python'):continue
        if any(Path(arg).name in names and (arg.startswith('scripts/') or str(ROOT/'scripts') in arg) for arg in args[1:]):
            found.append(line.strip())
    if found:raise RuntimeError('Project runner already active: '+repr(found))
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only',action='store_true');parser.add_argument('--plan',type=Path)
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if args.prepare_only==bool(args.plan):parser.error('Choose --prepare-only or --plan')
    out=args.out.resolve()
    if out.exists():parser.error('Output exists: use a new run ID; no resume/overwrite')
    # Match the existing runners' nonblocking lock before any Docker operations.
    with acquire(ROOT):
        check_other_runners()
        data=inputs()
        if not args.prepare_only:
            plan=read(args.plan)
            if data!=plan['inputs'] or protected_hashes()!=plan['protected_hashes'] or code_hashes()!=plan['code_hashes'] or index_hash()!=plan['index_sha256']:
                parser.error('Prepared source/input/index changed; create a new prepared plan')
            if not plan.get('preflight_pass'):parser.error('Prepared checks failed')
            if sys.executable!=plan['interpreter']:parser.error('Use the interpreter recorded in the prepared plan')
            v.lab.require_root()
            out.mkdir(parents=True)
            save(out/'plan.json',plan)
            check_dependencies(out)
            return execute(plan,out)
        out.mkdir(parents=True)
        check_dependencies(out)
        plan={'inputs':data,'interpreter':sys.executable,'protected_hashes':protected_hashes(),'code_hashes':code_hashes(),'index_sha256':index_hash()}
        command(['ps','-eo','pid,args'],out/'processes',timeout=20)
        command(['docker','ps','-a','--format','{{json .}}'],out/'containers',timeout=20)
        rows=[]
        for item in data:
            _,_,topology,_=load_public(ROOT,item['case_id'],'dev')
            evidence=Evidence(out/'syntax'/item['label'])
            report=syntax_checker({p.stem:p for p in Path(item['source']).glob('*.conf')},topology,read(ROOT/'labs/triangle3/images.lock.json'),evidence).to_dict()
            evidence.save('report.json',report)
            expected='fail' if item['kind']=='gate' else 'pass'
            rows.append({'label':item['label'],'expected':expected,'actual':report['status'],'pass':report['status']==expected})
            print(item['label'],report['status'],flush=True)
        plan['preflight_pass']=all(r['pass'] for r in rows);plan['syntax_checks']=rows
        save(out/'plan.json',plan);save(out/'summary.json',{'status':'prepared' if plan['preflight_pass'] else 'blocked','syntax_checks':rows,'plan':str(out/'plan.json'),'integration':'not_run'})
        return 0 if plan['preflight_pass'] else 2


if __name__=='__main__':
    sys.exit(main())
