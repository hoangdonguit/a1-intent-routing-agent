"""Versioned dev controls: real FRR/Batfish, optionally common root lab. No LLM."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from benchmark_evaluator import ROOT, evaluate, v
from benchmark_faults import mutate
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.batfish import dump, verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import Evidence, syntax_checker

VERSION = 'ebgp-calibration-v1'
VARIANTS = ('reference', 'missing_import', 'missing_export', 'missing_both',
            'wrong_remote_as', 'prefix_fault')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    entries = []
    manifest = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())
    for entry in manifest['entries']:
        if entry['split'] != 'dev' or entry['task_group'] != 'ebgp_prefix':
            continue
        case = ROOT / entry['path']
        public = json.loads((case / 'public.json').read_text())
        for variant in VARIANTS:
            target = out / entry['case_id'] / variant
            if variant == 'prefix_fault':
                fault = mutate(case, public, target)
            else:
                shutil.copytree(case / 'reference', target)
                fault = None
                for conf in target.glob('*.conf'):
                    lines = conf.read_text().splitlines()
                    if variant.startswith('missing_'):
                        directions = {'missing_import': ('in',), 'missing_export': ('out',),
                                      'missing_both': ('in', 'out')}[variant]
                        lines = [s for s in lines if not ('neighbor ' in s and ' route-map ' in s
                                 and s.split()[-1] in directions)]
                    if variant == 'wrong_remote_as' and conf.name == 'R1.conf':
                        lines = [s.rsplit(' ', 1)[0] + ' 65500' if ' remote-as ' in s else s for s in lines]
                    conf.write_text('\n'.join(lines) + '\n')
            entries.append({'case_id': entry['case_id'], 'variant': variant,
                            'configs': str(target.resolve()), 'expected_lab': 'pass' if variant == 'reference' else 'fail',
                            'target': fault})
    sources = [*sorted((ROOT / 'src').rglob('*.py')), *[ROOT / 'scripts' / name for name in
               ('calibrate_ebgp.py', 'benchmark_evaluator.py', 'benchmark_faults.py', 'verify_dev.py',
                'six_lab.py', 'lab.py', 'capture_icmp.py')],
               *sorted((ROOT / 'data/benchmark').rglob('*')),
               *sorted((ROOT / 'labs').rglob('images.lock.json'))]
    hashes = {str(p.resolve()): sha(p) for p in sources if p.is_file()}
    hashes.update({str(p.resolve()): sha(p) for p in out.rglob('*.conf')})
    dump(out / 'plan.json', {'version': VERSION, 'prepared_at': datetime.now().astimezone().isoformat(),
         'scope': 'dev only; positive plus independent seeded faults; no generation; no grading change',
         'entries': entries, 'sha256': hashes})
    print(out / 'plan.json')


def run(source, out, lab=False):
    plan = json.loads((source / 'plan.json').read_text())
    if plan['version'] != VERSION or any(sha(p) != h for p, h in plan['sha256'].items()):
        raise RuntimeError('Frozen calibration code/input changed; prepare a new versioned plan')
    if lab:
        v.lab.require_root()
    out.mkdir(parents=True, exist_ok=False)
    dump(out / 'plan.json', plan)
    rows, restore = [], []
    try:
        for entry in plan['entries']:
            cid = entry['case_id']
            dest = out / cid / entry['variant']
            if lab:
                result = evaluate(cid, 'dev', Path(entry['configs']), dest)
            else:
                dest.mkdir(parents=True)
                public, case, topology, base = load_public(ROOT, cid, 'dev')
                manifest = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())
                directory = ROOT / next(e['path'] for e in manifest['entries'] if e['case_id'] == cid and e['split'] == 'dev')
                raw = json.loads((directory / 'oracle.json').read_text())
                oracle = CaseOracle.from_dict({k: x for k, x in raw.items() if k != 'prefix_checks'}, topology)
                configs = {p.stem: p for p in Path(entry['configs']).glob('*.conf')}
                syntax = syntax_checker(configs, topology, json.loads((ROOT / 'labs/triangle3/images.lock.json').read_text()), Evidence(dest / 'syntax')).to_dict()
                reports = [syntax]
                if syntax['status'] == 'pass':
                    reports.append(verify(topology, oracle, configs, dest / 'batfish',
                                          public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', [])))
                result = {'reports': reports, 'status': 'environment_error' if any(r['status'] == 'environment_error' for r in reports)
                          else 'fail' if any(r['status'] == 'fail' for r in reports) else 'pass'}
                dump(dest / 'result.json', result)
            statuses = {r['tool']: r['status'] for r in result['reports']}
            row = dict(entry, observed=result['status'], tool_statuses=statuses,
                       result=str((dest / 'result.json').resolve()))
            row['lab_matches_expected'] = statuses.get('lab_ping_tester') == entry['expected_lab'] if lab else None
            rows.append(row)
            dump(out / 'progress.json', rows)
            print(cid, entry['variant'], statuses, flush=True)
    finally:
        if lab:
            for script, action in [('six_lab.py', 'destroy'), ('lab.py', 'reset')]:
                ev = Evidence(out / 'restore' / script)
                try:
                    proc = ev.run([sys.executable, str(ROOT / 'scripts' / script), action], timeout=600, check=False)
                    restore.append({'script': script, 'exit_code': proc.returncode, 'evidence': ev.last})
                except Exception as exc:
                    restore.append({'script': script, 'exit_code': None, 'error': str(exc)})
        dump(out / 'summary.json', {'version': VERSION, 'at': datetime.now().astimezone().isoformat(),
             'scope': 'common full evaluator' if lab else 'syntax/Batfish ONLY; not lab acceptance',
             'records': rows, 'restore': restore, 'complete': len(rows) == len(plan['entries']),
             'calibrated': lab and len(rows) == len(plan['entries']) and all(r['lab_matches_expected'] and r['observed'] == r['expected_lab'] for r in rows) and all(r['exit_code'] == 0 for r in restore)})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare', 'run'])
    p.add_argument('--source', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--lab', action='store_true')
    args = p.parse_args()
    if args.action == 'run' and not args.source:
        p.error('--source is required')
    with acquire(ROOT):
        if args.action == 'prepare':
            prepare(args.out.resolve())
        else:
            run(args.source.resolve(), args.out.resolve(), args.lab)


if __name__ == '__main__':
    main()
