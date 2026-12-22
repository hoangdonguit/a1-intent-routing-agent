"""Assignment-required metrics for a fresh-choice run, read only from its state.json.

Metrics (per task group x method, and per method over all groups):
- intent_satisfaction: final pass / trajectories; environment_error shown separately, never a pass.
- syntax_validity: share of model generations whose rendered FRR config passed the vtysh syntax checker.
  `round0` = first generation only (comparable across B1/A1/A2). `unique` = every generation except
  `cycle` rounds (a byte-identical repeat of the previous candidate, not re-evaluated). Generations the
  codec rejected before rendering (`codec_rejected`) count as not syntax-valid; interrupted rounds with
  no model response are excluded and counted in `no_response`.
- repair_rounds: per trajectory, model calls after round 0 (0 for B1); mean over trajectories, and the
  round index at which passing trajectories passed.
- cost per intent (= per trajectory): input/output tokens (only calls with measured tokens; unmeasured
  calls counted, never treated as 0), LLM seconds (API total, else HTTP), tool seconds, elapsed seconds.
Usage: python3 scripts/metrics_fresh_choice.py <run_dir> [--out file.json]
"""
import argparse
import json
import statistics
from pathlib import Path

METHODS = ('B1', 'A1', 'A2')


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _median(xs):
    return statistics.median(xs) if xs else None


def trajectory_row(t):
    calls = [r for r in t['records'] if r.get('raw_response_sha256')]
    row = {'status': t.get('status'), 'terminal': t.get('terminal'), 'calls': len(calls),
           'no_response': len(t['records']) - len(calls),
           'repair_calls': sum(1 for r in calls if r.get('round', 0) > 0),
           'passed_at_round': next((r['round'] for r in t['records'] if r.get('status') == 'pass'), None),
           'round0': None, 'syntax_unique': [0, 0], 'input_tokens': 0, 'output_tokens': 0,
           'tokens_unavailable_calls': 0, 'llm_seconds': 0.0, 'tool_seconds': 0.0, 'elapsed_seconds': 0.0}
    for r in calls:
        ok = r.get('rendered_frr_syntax_status') == 'pass'
        if r.get('round', 0) == 0:
            row['round0'] = ok
        if r.get('reason') != 'cycle':
            row['syntax_unique'][0] += ok
            row['syntax_unique'][1] += 1
        m = r.get('metrics') or {}
        if m.get('input_tokens') is None or m.get('output_tokens') is None:
            row['tokens_unavailable_calls'] += 1
        else:
            row['input_tokens'] += m['input_tokens']
            row['output_tokens'] += m['output_tokens']
        row['llm_seconds'] += m.get('api_total_seconds') or r.get('http_seconds') or 0.0
        row['tool_seconds'] += r.get('tool_seconds') or 0.0
        row['elapsed_seconds'] += r.get('elapsed_seconds') or 0.0
    return row


def summarize(rows):
    n = len(rows)
    r0 = [r['round0'] for r in rows if r['round0'] is not None]
    su = [sum(r['syntax_unique'][0] for r in rows), sum(r['syntax_unique'][1] for r in rows)]
    passed = [r['passed_at_round'] for r in rows if r['passed_at_round'] is not None]
    out = {'trajectories': n,
           'intent_satisfaction': {'pass': sum(r['status'] == 'pass' for r in rows),
                                   'fail': sum(r['status'] == 'fail' for r in rows),
                                   'environment_error': sum(r['status'] == 'environment_error' for r in rows),
                                   'rate': (sum(r['status'] == 'pass' for r in rows) / n) if n else None},
           'syntax_validity': {'round0_valid': sum(r0), 'round0_generations': len(r0),
                               'round0_rate': (sum(r0) / len(r0)) if r0 else None,
                               'unique_valid': su[0], 'unique_generations': su[1],
                               'unique_rate': (su[0] / su[1]) if su[1] else None},
           'repair_rounds': {'mean_per_trajectory': _mean([r['repair_calls'] for r in rows]),
                             'max': max((r['repair_calls'] for r in rows), default=None),
                             'mean_round_of_pass': _mean(passed),
                             'passes_after_repair': sum(1 for p in passed if p > 0)},
           'calls': sum(r['calls'] for r in rows), 'no_response_rounds': sum(r['no_response'] for r in rows),
           'tokens_unavailable_calls': sum(r['tokens_unavailable_calls'] for r in rows)}
    for key in ('input_tokens', 'output_tokens', 'llm_seconds', 'tool_seconds', 'elapsed_seconds'):
        vals = [r[key] for r in rows]
        out[key] = {'total': round(sum(vals), 3), 'mean_per_intent': _mean(vals), 'median_per_intent': _median(vals)}
    return out


def metrics(run):
    state = json.loads((Path(run) / 'state.json').read_text())
    rows = {}
    for t in state['trajectories'].values():
        rows.setdefault((t['task_group'], t['method']), []).append(trajectory_row(t))
    groups = sorted({g for g, _ in rows})
    return {'run': str(run), 'planned': state.get('planned'),
            'trajectories_recorded': len(state['trajectories']),
            'by_group': {g: {m: summarize(rows[(g, m)]) for m in METHODS if (g, m) in rows} for g in groups},
            'by_method': {m: summarize([r for (g, mm), rs in rows.items() if mm == m for r in rs]) for m in METHODS}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--out')
    a = ap.parse_args()
    result = metrics(a.run)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text + '\n')
    else:
        print(text)


if __name__ == '__main__':
    main()
