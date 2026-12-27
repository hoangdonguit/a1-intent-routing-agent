"""OSPF round diagnostics from closed fresh-choice runs (read-only): how many distinct round-0 candidates exist, and how
many repair rounds FRR's parser rejected because of a misplaced or malformed `ip ospf` command.

`wrong_context` = a rejected `ip ospf ...` statement that sits outside an `interface` block of the candidate file.
Usage: python3 scripts/ospf_round_diagnostics.py <run> [<run> ...] --out results/new-file.json
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from compare_fresh_choice_arms import load_run


def block_of(config, line):
    for text in reversed(config.read_text().splitlines()[:line - 1]):
        if text and not text.startswith((' ', '!')):
            return text.split()[0]
    return None


def diagnose(run):
    rounds0, methods = defaultdict(set), defaultdict(lambda: defaultdict(int))
    for t in load_run(run):
        if t['task_group'] != 'ospf':
            continue
        for i, r in enumerate(t['records']):
            if i == 0:
                rounds0[r.get('candidate_sha256')].add(t['case_id'])
                continue
            row = methods[t['method']]
            row['repair_rounds'] += 1
            if r.get('rendered_frr_syntax_status') != 'fail':
                continue
            row['syntax_rejected'] += 1
            folder = Path(r['directory'])
            bad = [(e['device'], s) for e in json.loads((folder / 'result.json').read_text())['errors'] if e.get('tool') == 'syntax_checker'
                   for s in e['observed']['diagnostics']['rejected_statements'] if s['statement'].startswith('ip ospf')]
            row['with_rejected_ip_ospf'] += bool(bad)
            row['with_wrong_context'] += any(block_of(folder / 'configs' / f'{d}.conf', s['line']) != 'interface' for d, s in bad)
    return {'round0_candidates': {str(k): sorted(v) for k, v in rounds0.items()}, 'repair': {m: dict(v) for m, v in methods.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('runs', nargs='+')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f'{a.out} exists')
    result = {r: diagnose(r) for r in a.runs}
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    for r, v in result.items():
        print(r, {k[:8]: len(c) for k, c in v['round0_candidates'].items()}, v['repair'])


if __name__ == '__main__':
    main()
