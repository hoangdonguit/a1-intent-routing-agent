"""Reference and fault controls for the extension-2 cases (docs/GIAO_THUC_PHU_LUC_1h.md). No model. Terminal sudo.

Same procedure as scripts/extension_controls.py, through the same locked evaluator (ops/ext2_common.py only adds the
extension-2 entries to the merged manifest). Criterion v2 (scripts/derive_extension_controls_v2.py), fixed before any
model run on these cases: usable = reference 'pass' AND base not 'pass' AND the base result holds at least one
definitive 'fail' check. Cases that fail it are reported and excluded. Output: <out>/summary.json (+ per-case results).
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import ext2_common as x2


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--cases', nargs='*', help='subset (default: all extension-2 cases)')
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        ap.error('Output exists; choose a new --out')
    be = x2.ext_v14.BE
    be.v.lab.require_root()
    cases = a.cases or (x2.cases('ext2_six') + x2.cases('ext2_tri_ospf'))
    out.mkdir(parents=True)
    rows, started = [], time.monotonic()
    summary = out / 'summary.json'
    for cid in cases:
        row = {'case_id': cid}
        for kind in ('reference', 'base'):
            try:
                r = be.evaluate(cid, 'extension', x2.EXT2 / cid / kind, out / kind / cid)
            except Exception as exc:  # recorded, never counted as a control success
                r = {'status': 'environment_error', 'errors': [{'status': 'environment_error', 'observed': str(exc)}]}
            row[kind] = r['status']
            if kind == 'base':
                row['base_definitive_fail'] = any(e.get('status') == 'fail' for e in r.get('errors', []))
            if kind == 'reference' and r['status'] != 'pass':
                row['reference_first_errors'] = [str(e)[:300] for e in r.get('errors', [])[:3]]
        row['usable'] = row['reference'] == 'pass' and row['base'] != 'pass' and row['base_definitive_fail']
        rows.append(row)
        print(cid, 'reference', row['reference'], 'base', row['base'], 'usable', row['usable'], flush=True)
        summary.write_text(json.dumps({'status': 'running', 'rows': rows}, indent=2) + '\n')
    restore = []
    for script, action in (('six_lab.py', 'destroy'), ('lab.py', 'reset')):
        rc = subprocess.run([sys.executable, str(ROOT / 'scripts' / script), action], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT).returncode
        restore.append({'script': script, 'action': action, 'exit_code': rc})
    value = {'status': 'completed', 'criterion': 'v2', 'cases': len(rows), 'usable': [r['case_id'] for r in rows if r['usable']],
             'not_usable': [r['case_id'] for r in rows if not r['usable']], 'rows': rows, 'restore': restore,
             'merged_manifest': str(x2.MERGED2), 'elapsed_seconds': time.monotonic() - started,
             'scope': 'evaluator controls only; no model call'}
    summary.write_text(json.dumps(value, indent=2) + '\n')
    print('usable', len(value['usable']), '/', len(rows), 'restore', [x['exit_code'] for x in restore])
    return 0 if all(x['exit_code'] == 0 for x in restore) else 2


if __name__ == '__main__':
    sys.exit(main())
