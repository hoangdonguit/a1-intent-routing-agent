"""Replay one saved fresh-choice trajectory for a demo: no model call, no lab change.

Prints the case intent, then per round: verdict, the first verifier errors (what the agent was told),
and which router config lines changed against the previous round.
Usage:
  python3 scripts/demo_fresh_choice.py runs/fresh-choice-eval_l0-20261212-01 evaluation_path_regression_05--A2--0
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def config_lines(round_dir):
    out = {}
    for f in sorted((Path(round_dir) / 'configs').glob('*.conf')):
        out[f.stem] = [l.rstrip() for l in f.read_text().splitlines() if l.strip() and not l.startswith('!')]
    return out


def diff(before, after):
    rows = []
    for node in sorted(set(before) | set(after)):
        b, a = before.get(node, []), after.get(node, [])
        rows += [f'  {node} - {l}' for l in b if l not in a]
        rows += [f'  {node} + {l}' for l in a if l not in b]
    return rows


def replay(run, key, max_errors=3):
    state = json.loads((Path(run) / 'state.json').read_text())
    t = state['trajectories'][key]
    lines = ['SAVED EVIDENCE REPLAY — no new generation, no lab change',
             f"{key}: method {t['method']}, final {t.get('status')} ({t.get('terminal')})"]
    public = ROOT / 'data/benchmark' / ('evaluation' if t['case_id'].startswith('evaluation_') else 'dev') / t['case_id'] / 'public.json'
    if public.exists():
        lines.append('Intent: ' + json.loads(public.read_text()).get('intent_vi', ''))
    prev = None
    for r in t['records']:
        d = Path(r['directory'])
        lines.append(f"\n-- round {r['round']}: {r['status']} ({r['reason']})")
        res = d / 'result.json'
        if res.exists():
            for e in json.loads(res.read_text()).get('errors', [])[:max_errors]:
                lines.append(f"  error {e.get('tool')} {e.get('device')} {e.get('property')}: expected {str(e.get('expected'))[:80]} observed {str(e.get('observed'))[:80]}")
        if (d / 'configs').exists():
            cur = config_lines(d)
            if prev is not None:
                changed = diff(prev, cur)
                lines.append('  config changes vs previous round:' if changed else '  config identical to previous round')
                lines += changed[:12]
            prev = cur
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run')
    ap.add_argument('key')
    a = ap.parse_args()
    print(replay(a.run, a.key))


if __name__ == '__main__':
    main()
