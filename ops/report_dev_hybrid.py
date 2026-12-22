"""Observed-only dev metrics; no imputation, result selection or primary writes."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.analysis import paired_bootstrap


def summarize(out):
    state = json.loads((out / 'state.json').read_text())
    manifest = json.loads((out / 'manifest.json').read_text())
    entries = {e['case_id']: json.loads((ROOT / e['path'] / 'public.json').read_text()) for e in manifest['cases']}
    groups = defaultdict(list)
    rows = []
    for key, trajectory in state['trajectories'].items():
        if not trajectory['terminal']:
            continue
        cid, method, repeat = key.split('--')
        records = trajectory['records']
        metrics = {}
        for name in ('input_tokens', 'output_tokens', 'api_total_seconds'):
            values = [r.get('metrics', {}).get(name) for r in records]
            metrics[name] = sum(values) if values and all(v is not None for v in values) else None
        syntax = [r['rendered_syntax_status'] for r in records if r.get('rendered_syntax_status') is not None]
        ir = [r['raw_ir_schema_valid'] for r in records if r.get('raw_ir_schema_valid') is not None]
        row = dict(case_id=cid, method=method, repeat=int(repeat), input_mode='vietnamese',
                   task_group=entries[cid]['task_group'], status=records[-1]['status'] if records else 'environment_error',
                   terminal=trajectory['terminal'], calls_observed=len(records), repairs_observed=max(0, len(records)-1),
                   milestones={str(i): next((r['status'] for r in records if r['round'] == i), None) for i in (1, 3, 5)},
                   metrics=metrics, syntax=dict(Counter(syntax)), raw_ir_schema=dict(Counter(map(str, ir))),
                   tool_seconds=sum(r['tool_seconds'] for r in records) if records and all('tool_seconds' in r for r in records) else None,
                   repeated_candidates=sum(r.get('repeated', False) for r in records))
        rows.append(row)
        groups[(row['task_group'], method)].append(row)
    tables = [dict(task_group=group, method=method, denominator=len(selected),
                   counts=dict(Counter(r['status'] for r in selected)),
                   mean_observed_repairs=sum(r['repairs_observed'] for r in selected)/len(selected))
              for (group, method), selected in sorted(groups.items())]
    comparisons = []
    if len(rows) == 72:
        for left, right in [('A1', 'B1'), ('A2', 'B1'), ('A2', 'A1')]:
            for group in sorted({r['task_group'] for r in rows}):
                try:
                    value = paired_bootstrap([r for r in rows if r['task_group'] == group], left, right)
                except ValueError as exc:
                    value = {'comparison': left+'-'+right, 'unavailable': str(exc)}
                comparisons.append(dict(value, task_group=group))
    return dict(version=manifest['version'], scope='new composite dev only; B0 excluded; primary unchanged',
                completed=len(rows), planned=72, groups=tables, trajectories=rows, comparisons=comparisons,
                ci_policy='10000 case-cluster bootstrap within task group; all repeats retained; absent until72 terminal trajectories',
                unavailable=['regression/breakage aggregation not implemented in this report'],
                warning='IR validity is not rendered FRR syntax validity or full pass; missing milestones remain null.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'runs/dev-hybrid-20261124-02')
    args = parser.parse_args()
    result = summarize(args.out)
    (args.out / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ('completed', 'planned', 'groups')}, ensure_ascii=False, indent=2))
