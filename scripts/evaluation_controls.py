"""Evaluation reference/fault readiness only. Never invokes a model or benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from replay_dev_env_audit import ROOT, check_other_runners, check_dependencies, code_hashes
from benchmark_evaluator import v
from a1_intent_routing.agent import save


def protected():
    files = [ROOT/'.git/index']
    for folder in ('data/benchmark','topologies','prompts','configs','labs'):
        files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file()
                     and not any(x.startswith('clab-') or x=='__pycache__' for x in p.parts))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve()
    if out.exists():parser.error('Output exists; no overwrite or resume')
    v.lab.require_root();check_other_runners()
    out.mkdir(parents=True)
    before=protected();code=code_hashes();commands=[];error=None;restore=[]
    save(out/'manifest.json',{'scope':'evaluation references and seeded faults only; no model',
         'protected_hashes':before,'code_hashes':code,'interpreter':sys.executable})
    def command(label,arguments):
        path=out/(label+'.log')
        with path.open('w') as log:
            result=subprocess.run([sys.executable,*map(str,arguments)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        row={'step':label,'argv':[sys.executable,*map(str,arguments)],'exit_code':result.returncode,'log':str(path)}
        commands.append(row);save(out/'commands.json',commands)
        return result.returncode
    try:
        check_dependencies(out)
        if command('references',[ROOT/'scripts/benchmark_lab.py','--split','evaluation','--out',out/'references']):
            raise RuntimeError('Reference verification failed; see references.log, faults not started')
        if command('faults',[ROOT/'scripts/benchmark_faults.py','--split','evaluation','--lab','--out',out/'faults']):
            raise RuntimeError('Fault verification failed; see faults.log')
    except Exception as exc:error=str(exc)
    finally:
        for label,script,action in [('restore-six','six_lab.py','destroy'),('restore-triangle','lab.py','reset')]:
            try:
                rc=command(label,[ROOT/'scripts'/script,action]);restore.append({'step':label,'exit_code':rc,'log':str(out/(label+'.log'))})
            except Exception as exc:restore.append({'step':label,'exit_code':None,'error':str(exc)})
        entries=json.loads((ROOT/'data/benchmark/manifest.json').read_text())['entries']
        expected={e['case_id'] for e in entries if e['split']=='evaluation'}
        verified=[]
        for cid in sorted(expected):
            p=out/'references'/cid/'result.json'
            if p.is_file():
                r=json.loads(p.read_text())
                if r['status']=='pass' and {'syntax_checker','batfish_verifier','lab_ping_tester'} <= {x['tool'] for x in r['reports']}:verified.append(cid)
        p=out/'faults/summary.json';faults=json.loads(p.read_text()) if p.is_file() else {}
        fault_ok=faults.get('all_assertions_pass') is True and {e['case_id'] for e in faults.get('entries',[])}==expected
        integrity=before==protected() and code==code_hashes()
        complete=error is None and set(verified)==expected and fault_ok and integrity and len(restore)==2 and all(x['exit_code']==0 for x in restore)
        save(out/'summary.json',{'status':'completed' if complete else 'blocked','first_error':error,
             'reference_pass':verified,'expected_cases':sorted(expected),'fault_assertions_pass':fault_ok,
             'restore':restore,'protected_and_code_unchanged':integrity,
             'scope':'controls only; does not resolve public input mode parity or authorize benchmark'})
    return 0 if complete else 2


if __name__=='__main__':sys.exit(main())
