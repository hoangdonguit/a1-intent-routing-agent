"""Controls of the hybrid eBGP evaluator (bgp_hybrid_eval, split-aware load_case from ops/run_fresh_choice_ebgp_eval_v2.py)
on the 6 evaluation eBGP cases. No model. Terminal sudo. Reference config must PASS; unmodified base must not pass.
Required before row eBGP-eval v2 may freeze or run (docs/GIAO_THUC_PHU_LUC_1e.md). Output: <out>/summary.json."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_ebgp_eval_v2 as v2row
from a1_intent_routing.run_lock import acquire

CASES = [e['case_id'] for e in json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
         if e['split'] == 'evaluation' and e['task_group'] == 'ebgp_prefix']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        ap.error('Output exists; choose a new --out')
    v2row.ext_v14.BE.v.lab.require_root()
    out.mkdir(parents=True)
    rows, started, summary = [], time.monotonic(), out / 'summary.json'
    with acquire(ROOT):
        for cid in CASES:
            row = {'case_id': cid}
            for kind, ok in (('reference', lambda s: s == 'pass'), ('base', lambda s: s == 'fail')):
                try:
                    r = v2row.hybrid.evaluate(ROOT, cid, ROOT / 'data/benchmark/evaluation' / cid / kind, out / kind / cid)
                    status = r['status']
                except Exception as exc:  # recorded, never counted as a control success
                    status, r = 'environment_error', {'errors': [f'{type(exc).__name__}: {exc}']}
                row[kind], row[kind + '_ok'] = status, ok(status)
                if not row[kind + '_ok']:
                    row[kind + '_first_errors'] = [str(e)[:300] for e in r.get('errors', [])[:3]]
            row['usable'] = row['reference_ok'] and row['base_ok']
            rows.append(row)
            print(cid, 'reference', row['reference'], 'base', row['base'], 'usable', row['usable'], flush=True)
            summary.write_text(json.dumps({'status': 'running', 'rows': rows}, indent=2) + '\n')
        restore = []
        for script, action in (('six_lab.py', 'destroy'), ('lab.py', 'reset')):
            rc = subprocess.run([sys.executable, str(ROOT / 'scripts' / script), action], cwd=ROOT,
                                stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT).returncode
            restore.append({'script': script, 'action': action, 'exit_code': rc})
    value = {'status': 'completed', 'evaluator': 'bgp_hybrid_eval (split-aware load_case)', 'cases': len(rows),
             'usable': [r['case_id'] for r in rows if r['usable']], 'not_usable': [r['case_id'] for r in rows if not r['usable']],
             'rows': rows, 'restore': restore, 'elapsed_seconds': time.monotonic() - started,
             'scope': 'evaluator controls only; no model call'}
    summary.write_text(json.dumps(value, indent=2) + '\n')
    print('usable', len(value['usable']), '/', len(rows), 'restore', [x['exit_code'] for x in restore])
    return 0 if all(x['exit_code'] == 0 for x in restore) else 2


if __name__ == '__main__':
    sys.exit(main())
