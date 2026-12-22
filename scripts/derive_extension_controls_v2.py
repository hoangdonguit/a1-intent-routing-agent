"""Control criterion v2 for the extension cases, derived read-only from a completed controls run. No model, no lab.

v1 (scripts/extension_controls.py) required base == 'fail'. For OSPF the base config runs no OSPF at all, so the lab
tester stops on an empty OSPF neighbor table ('Unsupported FRR OSPF neighbor JSON shape' -> environment_error) while
Batfish gives a definitive fail. The purpose of the control is that the evaluator never passes a wrong config, so v2:
reference == 'pass' AND base != 'pass' AND the base result holds at least one definitive 'fail' check.
Changed after seeing controls only (no model output exists for these cases); disclosed in docs/GIAO_THUC_PHU_LUC_1b.md.
"""
import argparse
import json
from pathlib import Path


def derive(run):
    run = Path(run)
    src = json.loads((run / 'summary.json').read_text())
    rows = []
    for r in src['rows']:
        base = json.loads((run / 'base' / r['case_id'] / 'result.json').read_text())
        definitive = [e for e in base.get('errors', []) if e.get('status') == 'fail']
        ok = r['reference'] == 'pass' and base['status'] != 'pass' and bool(definitive)
        rows.append(dict(r, base_definitive_fail=bool(definitive), usable_v1=r['usable'], usable=ok))
    return {'status': 'completed' if src.get('status') == 'completed' else 'incomplete', 'criterion': 'v2',
            'source': str(run / 'summary.json'), 'usable': [r['case_id'] for r in rows if r['usable']],
            'not_usable': [r['case_id'] for r in rows if not r['usable']], 'rows': rows}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    v = derive(a.run)
    Path(a.out).write_text(json.dumps(v, indent=2) + '\n')
    print('usable', len(v['usable']), 'not usable', v['not_usable'])
