"""Offline replays for fresh-choice v2. No model call, no lab, no write to runs/.

s1: replay every saved eBGP `codec_rejected` raw output of the closed v1 campaign
    through the unchanged codec (must still be rejected, recorded hashes unchanged)
    and estimate what the repeated-request guard would have skipped.
s2: replay hybrid OSPF/path passes through `parse_configs` (codec acceptance only).
"""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src')]
from a1_intent_routing import fresh_choice_controller as flow
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.bgp_public_prefix_requirements import build
from a1_intent_routing.one_pass import parse_configs

V1 = ROOT / 'runs/fresh-choice-dev-20261207-01'
HYBRID = ROOT / 'runs/dev-hybrid-20261124-02'
RESULTS = ROOT / 'results/fresh-choice-dev-v2-offline-20261208'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def closed_hashes():
    names = ('manifest.json', 'manifest.sha256', 'summary.json', 'state.json', 'freeze.json')
    value = {n: sha(V1 / n) for n in names}
    if value['manifest.json'] != (V1 / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Closed v1 manifest does not match its recorded hash')
    return value


def rows(root):
    """(trajectory key, case, method, rows by round) from saved record.json files."""
    result = {}
    for path in sorted((root / 'trials').glob('*/round-*/record.json')):
        key = path.parts[-3]
        result.setdefault(key, []).append((int(path.parts[-2].split('-')[1]), path.parent, read(path)))
    return {k: sorted(v, key=lambda x: x[0]) for k, v in result.items()}


def tokens(row):
    metrics = row.get('metrics') or {}
    return {'input': metrics.get('input_tokens'), 'output': metrics.get('output_tokens')}


def guard_simulation(trajectories):
    """Calls the guard would skip, using only saved request hashes."""
    skipped, by = [], Counter()
    for key, items in trajectories.items():
        seen = set()
        for index, (round_no, directory, row) in enumerate(items):
            h = row.get('messages_sha256')
            if round_no and h in seen:
                for later_round, later_dir, later in items[index:]:
                    t = tokens(later)
                    skipped.append({'trajectory': key, 'round': later_round, 'status': later.get('status'),
                                    'reason': later.get('reason'), **t})
                    by[key] += 1
                break
            seen.add(h)
    return skipped, by


def total(rows_, field):
    known = [r[field] for r in rows_ if isinstance(r[field], (int, float))]
    return {'tokens': sum(known), 'known_calls': len(known), 'unavailable_calls': len(rows_) - len(known)}


def s1(out):
    before = closed_hashes()
    trajectories = rows(V1)
    context = {}
    replayed, mismatches = [], []
    for key, items in trajectories.items():
        cid = key.split('--')[0]
        if 'ebgp_prefix' not in cid:
            continue
        if cid not in context:
            public, _, topology, base = load_public(ROOT, cid, 'dev')
            context[cid] = ({p['host']: p['prefix'] for p in build(public, topology)['prefix_requirements']}, base)
        prefixes, base = context[cid]
        for round_no, directory, row in items:
            if row.get('reason') != 'codec_rejected':
                continue
            raw = directory / 'raw-response.json'
            entry = {'trajectory': key, 'round': round_no, 'recorded_error': row.get('error'),
                     'raw_sha256_matches_record': sha(raw) == row.get('raw_response_sha256')}
            try:
                flow.parse_initial(read(raw), prefixes, base)
                entry['replayed'] = 'accepted'
            except Exception as exc:  # replay reports any codec outcome, accepted or rejected
                entry['replayed'] = 'rejected'
                entry['replayed_error'] = str(exc)
            detail = v2.undefined_bindings(read(raw)['message']['content'])
            entry['undefined_binding_values'] = sorted({b['value'] for b in detail['undefined_bindings']}) if detail else None
            entry['undefined_binding_count'] = len(detail['undefined_bindings']) if detail else None
            if entry['replayed'] != 'rejected' or entry['replayed_error'] != entry['recorded_error'] \
                    or not entry['raw_sha256_matches_record']:
                mismatches.append(entry)
            replayed.append(entry)
    skipped, by = guard_simulation(trajectories)
    all_rows = [{**tokens(r), **{'trajectory': k}} for k, items in trajectories.items() for _, _, r in items]
    after = closed_hashes()
    per_method = {}
    for method in ('A1', 'A2'):
        part = [s for s in skipped if '--' + method + '--' in s['trajectory']]
        per_method[method] = {'skipped_calls': len(part), 'input': total(part, 'input'), 'output': total(part, 'output')}
    saved_in, saved_out = total(skipped, 'input')['tokens'], total(skipped, 'output')['tokens']
    all_in, all_out = total(all_rows, 'input')['tokens'], total(all_rows, 'output')['tokens']
    value = {
        'version': 'fresh-choice-v2-s1-replay-v1',
        'scope': 'verifier-only replay of saved v1 outputs; zero model calls, zero lab deploys; not a v2 result',
        'closed_campaign_hashes': {'before': before, 'after': after, 'unchanged': before == after},
        'ebgp_codec_replay': {
            'replayed': len(replayed), 'still_rejected_same_error': len(replayed) - len(mismatches),
            'mismatches': mismatches, 'by_error': dict(Counter(e['replayed_error'] for e in replayed if 'replayed_error' in e)),
            'undefined_values': dict(Counter(v for e in replayed for v in (e['undefined_binding_values'] or []))),
            'entries': replayed},
        'guard_estimate': {
            'rule': 'repair request messages_sha256 already sent earlier in the same trajectory -> stop, no model call',
            'skipped_calls': len(skipped), 'skipped_trajectories': len(by),
            'skipped_statuses': {f"{k[0]}/{k[1]}": v for k, v in Counter((s['status'], s['reason']) for s in skipped).items()},
            'skipped_tokens': {'input': saved_in, 'output': saved_out, 'total': saved_in + saved_out,
                               'unavailable_calls': sum(s['input'] is None or s['output'] is None for s in skipped)},
            'campaign_tokens': {'input': all_in, 'output': all_out, 'total': all_in + all_out},
            'campaign_calls': len(all_rows), 'per_method': per_method,
            'assumptions': ['the saved v1 prompt/payloads are replayed; the model is deterministic at temperature 0',
                            'upper-bound estimate for v1; v2 prompt may change round-0 output and the duplicate pattern',
                            'guard never hides a pass: every skipped round was recorded as fail']},
    }
    value['guard_estimate']['guard_hides_no_pass'] = all(s['status'] == 'fail' for s in skipped)
    out.mkdir(parents=True, exist_ok=True)
    target = out / 's1-replay.json'
    if target.exists():
        raise RuntimeError('Preserve existing receipt: ' + str(target))
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: value[k] for k in ('closed_campaign_hashes',)} | {
        'replayed': value['ebgp_codec_replay']['replayed'],
        'same_error': value['ebgp_codec_replay']['still_rejected_same_error'],
        'skipped_calls': len(skipped), 'skipped_tokens': value['guard_estimate']['skipped_tokens'],
        'guard_hides_no_pass': value['guard_estimate']['guard_hides_no_pass']}, indent=2))
    if mismatches or before != after:
        raise SystemExit('Replay mismatch or historical drift; see receipt')


def s2(out):
    entries = []
    for key, items in rows(HYBRID).items():
        cid = key.split('--')[0]
        if cid.startswith('dev_static') or cid.startswith('dev_ebgp'):
            continue
        for round_no, directory, row in items:
            if row.get('status') != 'pass':
                continue
            _, _, _, base = load_public(ROOT, cid, 'dev')
            entry = {'trajectory': key, 'round': round_no}
            try:
                configs = parse_configs(read(directory / 'raw-response.json'), base)
                entry['parse_configs'] = 'accepted'
                saved = {p.stem: p.read_text() for p in (directory / 'configs').glob('*.conf')}
                entry['configs_equal_saved'] = configs == saved
            except Exception as exc:
                entry.update(parse_configs='rejected', error=str(exc))
            entries.append(entry)
    ok = [e for e in entries if e['parse_configs'] == 'accepted' and e['configs_equal_saved']]
    value = {'version': 'fresh-choice-v2-s2-hybrid-replay-v1',
             'scope': 'codec acceptance of saved hybrid OSPF/path passes (frr-system-v4); '
                      'does not show the v4 prompt makes a model generate them',
             'source': str(HYBRID.relative_to(ROOT)), 'replayed': len(entries), 'accepted_and_equal': len(ok),
             'entries': entries}
    out.mkdir(parents=True, exist_ok=True)
    target = out / 's2-hybrid-replay.json'
    if target.exists():
        raise RuntimeError('Preserve existing receipt: ' + str(target))
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: value[k] for k in ('replayed', 'accepted_and_equal')}))
    if len(ok) != len(entries):
        raise SystemExit('Hybrid replay mismatch; see receipt')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['s1', 's2'])
    parser.add_argument('--out', type=Path, default=RESULTS)
    args = parser.parse_args()
    {'s1': s1, 's2': s2}[args.action](args.out.resolve())
