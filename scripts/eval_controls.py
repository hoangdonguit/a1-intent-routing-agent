"""Reference and fault controls for the 24 evaluation cases (static/OSPF/eBGP/path); copy of scripts/extension_controls.py with the evaluation split. No model. Terminal sudo.

For each case: the reference config must PASS the real evaluator (syntax + Batfish + lab), and the unmodified base config
(no intent-specific routing) must FAIL. Only cases whose controls both hold may be used for any model run; the rest are
reported and excluded by this rule, written before any model run on these cases.
Output: <out>/summary.json, per-case result.json under <out>/reference/<case> and <out>/base/<case>.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import ext_common as ec

EVAL_CASES = [e['case_id'] for e in json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
              if e['split'] == 'evaluation']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--cases', nargs='*', help='subset of case ids (default: all 24 evaluation cases)')
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        ap.error('Output exists; choose a new --out')
    be = ec.install_evaluator()
    be.v.lab.require_root()
    cases = a.cases or EVAL_CASES
    out.mkdir(parents=True)
    rows, started = [], time.monotonic()
    summary = out / 'summary.json'
    for cid in cases:
        row = {'case_id': cid}
        for kind, expect in (('reference', 'pass'), ('base', 'fail')):
            try:
                r = be.evaluate(cid, 'evaluation', ROOT / 'data/benchmark/evaluation' / cid / kind, out / kind / cid)
                status = r['status']
            except Exception as exc:  # recorded, never counted as a control success
                status, r = 'environment_error', {'errors': [str(exc)]}
            row[kind] = status
            row[kind + '_ok'] = status == expect
            if status != expect:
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
    value = {'status': 'completed', 'cases': len(rows), 'usable': [r['case_id'] for r in rows if r['usable']],
             'not_usable': [r['case_id'] for r in rows if not r['usable']], 'rows': rows, 'restore': restore,
             'merged_manifest': str(ec.MERGED), 'split': str(ec.SPLIT), 'elapsed_seconds': time.monotonic() - started,
             'scope': 'evaluator controls only; no model call'}
    summary.write_text(json.dumps(value, indent=2) + '\n')
    print('usable', len(value['usable']), '/', len(rows), 'restore', [x['exit_code'] for x in restore])
    return 0 if all(x['exit_code'] == 0 for x in restore) else 2


if __name__ == '__main__':
    sys.exit(main())
