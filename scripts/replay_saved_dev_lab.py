"""Freeze then replay saved dev candidates through all real tools; no generation."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from dev_remediation_pilot import ROOT, read, save, sha
from benchmark_evaluator import evaluate, v
from a1_intent_routing.run_lock import acquire


def validate(plan):
    for name, digest in plan['source_sha256'].items():
        if sha(Path(name)) != digest:
            raise RuntimeError('Frozen replay input changed: '+name)
    return plan['entries']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare', 'check', 'run'])
    p.add_argument('--source', type=Path)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    if a.action == 'prepare':
        if not a.source or a.plan.exists():
            p.error('New --plan and completed --source required')
        summary = read(a.source/'summary.json')
        expected = 8 if summary.get('version') == 'vi-en-dev-v1' else summary.get('planned',2)
        if expected not in (1,2,8):
            raise ValueError('Unexpected dev replay scope')
        if summary.get('first_error') or len(summary['records']) != expected:
            raise RuntimeError('Source is incomplete; preserve it and audit before replay')
        entries = []
        paths = [a.source/'summary.json', a.source/'plan.json', Path(__file__).resolve(),
                 *sorted((ROOT/'scripts').glob('*.py')), *sorted((ROOT/'src').rglob('*.py'))]
        for row in summary['records']:
            cid = row['case_id']
            if cid not in ('dev_static_01','dev_ospf_01','dev_path_regression_01','dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
                raise ValueError('Only predeclared dev diagnostics supported')
            label = cid + ('-'+row['language'] if 'language' in row else '')
            directory = a.source/label
            record = read(directory/'record.json')
            paths += [directory/'record.json', directory/'request.json', directory/'raw-response.json']
            for name, digest in record['candidate_sha256'].items():
                candidate = directory/'candidate'/name
                assert sha(candidate) == digest
                paths.append(candidate)
            if not record['candidate_sha256']:
                raise RuntimeError('No materialized candidate: '+cid)
            entries.append({'case_id': cid, 'label': label, 'configs': str((directory/'candidate').resolve())})
        a.plan.parent.mkdir(parents=True, exist_ok=True)
        save(a.plan, {'scope': 'All predeclared saved dev candidates, no generation, no best-of selection',
                     'entries': entries, 'source_sha256': {str(x.resolve()): sha(x) for x in paths}})
        print('Prepared',len(entries),'saved candidates')
        return
    plan = read(a.plan)
    entries = validate(plan)
    if a.action == 'check':
        print('Replay inputs and code hashes verified:',len(entries),'candidates; no lab mutation')
        return
    if not a.out:
        p.error('--out required')
    with acquire(ROOT):
        v.lab.require_root()
        a.out.mkdir(parents=True, exist_ok=False)
        save(a.out/'plan.json', plan)
        rows = []; failure = None; restore = None
        try:
            for entry in entries:
                result = evaluate(entry['case_id'], 'dev', Path(entry['configs']), a.out/entry['label'])
                rows.append({'case_id': entry['case_id'], 'label': entry['label'], 'status': result['status']})
                save(a.out/'progress.json',rows)
                print(entry['case_id'],result['status'],flush=True)
                if result['status']=='environment_error':
                    failure='Environment failure retained; stop before next candidate'
                    tools={r['tool']:r['status'] for r in result.get('reports',[])}
                    save(a.out/'stop-reason.json',{'case_id':entry['case_id'],'tool_statuses':tools,
                         'disagreements':len(result.get('disagreements',[])),
                         'errors':result.get('errors',[]),'result':str(a.out/entry['label']/'result.json'),
                         'unattempted':[e['label'] for e in entries[len(rows):]]})
                    print('STOP',entry['case_id'],tools,'disagreements',len(result.get('disagreements',[])),
                          'see',a.out/'stop-reason.json',flush=True)
                    break
        except Exception as exc:
            failure = f'{type(exc).__name__}: {exc}'
            raise
        finally:
            try:
                subprocess.run([sys.executable,str(ROOT/'scripts/six_lab.py'),'destroy'],check=True,timeout=180)
                session = v.lab.Session('saved-dev-replay-final-restore')
                v.lab.destroy(session); v.lab.deploy(session)
                session.finish('pass','restored triangle3 static base')
                restore = 'pass'
            except Exception as exc:
                restore = f'{type(exc).__name__}: {exc}'
                raise
            finally:
                save(a.out/'summary.json',{'records':rows,'first_error':failure,'restore':restore,'model_calls':0})
        return 2 if failure or restore!='pass' else 0


if __name__ == '__main__':
    raise SystemExit(main())
