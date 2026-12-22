"""Show actual saved repair trajectory; no model generation or lab mutation."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=Path('runs/acceptance-20261114/dev-agents-v3'))
    parser.add_argument('--case', default='dev_static_01')
    parser.add_argument('--method', choices=['B1', 'A1', 'A2'], default='A2')
    parser.add_argument('--repeat', type=int, default=0)
    args = parser.parse_args()
    rows = json.loads((args.run/'results.json').read_text())
    row = next(r for r in rows if r['case_id'] == args.case and r['method'] == args.method and r['repeat'] == args.repeat)
    print('SAVED EVIDENCE REPLAY — no new generation; not a live self-repair demonstration')
    print(args.case, args.method, 'repeat', args.repeat, 'terminal', row['status'])
    for name in row.get('rounds', []):
        p = Path(name)
        record = json.loads(p.read_text())
        result = record['evaluation']
        print('round', record['repair_index'], 'status', result['status'], 'metrics', record.get('metrics'))
        print('record:', p)
        if record.get('feedback_selection'):
            print('feedback:', record['feedback_selection'])
        for error in result.get('errors', [])[:3]:
            print('error:', error.get('tool'), error.get('device'), error.get('property'))
    if len(row.get('rounds', [])) > 1 and row['status'] == 'pass':
        first = json.loads(Path(row['rounds'][0]).read_text())
        print('observed fail-to-pass:', first['evaluation']['status'] == 'fail')
    else:
        print('No observed fail-to-repair-to-full-pass in this trajectory.')


if __name__ == '__main__':
    main()
