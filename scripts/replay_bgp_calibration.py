"""Requery Batfish, pair with unchanged independent lab controls. No root/model."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from benchmark_evaluator import ROOT
from a1_intent_routing.batfish import ADAPTER_VERSION, dump, verify
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.evaluation import combine
from a1_intent_routing.run_lock import acquire


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_prefix_ids(report):
    """Same IDs as the common evaluator; preserve per-device prefix pairing."""
    for check in report.get('checks', []):
        if check['property'].startswith('prefix:'):
            check['property_id'] = str(check['device'])+':'+check['property']
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    with acquire(ROOT):
        plan = json.loads((args.source/'plan.json').read_text())
        original = json.loads((args.source/'summary.json').read_text())
        assert original['complete'] and len(original['records']) == 12
        assert all(r['exit_code'] == 0 for r in original['restore'])
        allowed = ROOT/'src/a1_intent_routing/batfish.py'
        for name, expected in plan['sha256'].items():
            if Path(name) != allowed:
                assert sha(name) == expected, 'Non-Batfish dependency changed: '+name
        args.out.mkdir(parents=True, exist_ok=False)
        manifest = json.loads((ROOT/'data/benchmark/manifest.json').read_text())
        rows = []
        for row in original['records']:
            old_path = Path(row['result'])
            old = json.loads(old_path.read_text())
            out = args.out/row['case_id']/row['variant']
            out.mkdir(parents=True)
            configs = {p.stem: p for p in (old_path.parent/'configs').glob('*.conf')}
            assert configs and all(sha(path) == sha(Path(row['configs'])/path.name) for path in configs.values())
            public, _, topology, _ = load_public(ROOT, row['case_id'], 'dev')
            case = ROOT/next(e['path'] for e in manifest['entries'] if e['case_id'] == row['case_id'])
            raw = json.loads((case/'oracle.json').read_text())
            oracle = CaseOracle.from_dict({k: v for k,v in raw.items() if k != 'prefix_checks'}, topology)
            reports = deepcopy([r for r in old['reports'] if r['tool'] != 'batfish_verifier'])
            assert {'syntax_checker', 'lab_ping_tester', 'protocol_scope'} <= {r['tool'] for r in reports}
            new_bf = verify(topology, oracle, configs, out/'batfish', public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', []))
            canonical_prefix_ids(new_bf)
            reports.append(new_bf)
            result = combine(reports)
            result['provenance'] = {'lab_reused_not_rerun': True, 'parent_result': str(old_path),
                                    'parent_sha256': sha(old_path), 'adapter_version': ADAPTER_VERSION,
                                    'candidate_sha256': {str(p): sha(p) for p in configs.values()}}
            dump(out/'result.json', result)
            record = {'case_id': row['case_id'], 'variant': row['variant'], 'expected': row['expected_lab'],
                      'before_status': old['status'], 'status': result['status'],
                      'disagreements_before': len(old.get('disagreements', [])),
                      'disagreements_after': len(result.get('disagreements', [])),
                      'assertion_pass': result['status'] == row['expected_lab'] and not result.get('disagreements'),
                      'result': str((out/'result.json').resolve())}
            rows.append(record)
            dump(args.out/'progress.json', rows)
            print(record['case_id'], record['variant'], record['status'], 'disagreements', record['disagreements_after'], flush=True)
        dump(args.out/'summary.json', {'adapter_version': ADAPTER_VERSION,
             'scope': 'fresh Batfish plus exact-config independent lab evidence from v2; no model or new lab',
             'parent_plan_sha256': sha(args.source/'plan.json'), 'current_adapter_sha256': sha(allowed),
             'records': rows, 'calibrated': len(rows) == 12 and all(r['assertion_pass'] for r in rows)})


if __name__ == '__main__':
    main()
