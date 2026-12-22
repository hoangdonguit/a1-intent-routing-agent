"""Offline validation of the M6 extension set: contracts, public/oracle equivalence, forwarding conflicts, uniqueness,
independence from data/benchmark, determinism. No tools, no lab; references stay UNVERIFIED."""
import argparse, json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from a1_intent_routing.contracts import Topology, NetworkCheck
import build_extension_benchmark as gen


def validate(root):
    manifest = json.loads((root / 'manifest.json').read_text())
    ids, prints, errors, counts = set(), set(), [], Counter()
    base_prints = gen.existing_fingerprints()
    for e in manifest['entries']:
        try:
            d = root / e['case_id']
            public = json.loads((d / 'public.json').read_text()); oracle = json.loads((d / 'oracle.json').read_text()); spec = public['specification']
            t = Topology.from_dict(json.loads((d / public['topology']).read_text()))
            assert e['case_id'] == public['case_id'] == oracle['case_id'] == spec['case_id'] and e['case_id'] not in ids
            ids.add(e['case_id'])
            for i, c in enumerate(spec['traffic']):
                NetworkCheck.parse(c, f'public.traffic[{i}]', t)
            canonical = lambda rows: sorted(json.dumps(x, sort_keys=True) for x in rows)
            assert canonical(spec['traffic']) == canonical(oracle['checks'] + oracle['regression_checks'])
            assert gen.consistent([c['required_path'] for c in spec['traffic'] if c['required_path']])
            fp = gen.fingerprint(e['task_group'], spec)
            assert fp not in prints and fp not in base_prints, 'duplicate scenario'
            prints.add(fp)
            assert 'ORACLE' not in json.dumps(public).upper() and 'prefix_checks' not in public
            for phase in ('base', 'reference'):
                assert sorted(p.stem for p in (d / phase).glob('*.conf')) == sorted(n.name for n in t.nodes if n.kind == 'router')
            counts[e['task_group']] += 1
        except Exception as exc:
            errors.append({'case_id': e['case_id'], 'error': f'{type(exc).__name__}: {exc}'})
    return {'validated_cases': len(ids), 'counts': dict(counts), 'errors': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT / 'data/extension')
    args = parser.parse_args()
    result = validate(args.root.resolve())
    with tempfile.TemporaryDirectory() as tmp:  # determinism: regenerating gives byte-identical manifest
        again = Path(tmp) / 'again'
        subprocess.run([sys.executable, str(ROOT / 'scripts/build_extension_benchmark.py'), '--out', str(again)], check=True, capture_output=True)
        keys = lambda m: [(e['case_id'], e['flows']) for e in json.loads((m / 'manifest.json').read_text())['entries']]
        same = all((again / e['case_id'] / n).read_bytes() == (args.root / e['case_id'] / n).read_bytes()
                   for e in json.loads((args.root / 'manifest.json').read_text())['entries'] for n in ('public.json', 'oracle.json'))
        result['deterministic'] = same and keys(again) == keys(args.root)
    result['scope'] = 'offline contracts/equivalence only; references UNVERIFIED'
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(bool(result['errors']) or not result['deterministic'])


if __name__ == '__main__':
    main()
