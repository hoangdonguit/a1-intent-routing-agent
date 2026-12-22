"""Predeclared 8 references + 8 faults + all 26 saved dev candidates, no generation."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from replay_bgp_calibration import ROOT, sha, dump, verify, load_public, CaseOracle, combine, acquire, ADAPTER_VERSION
from dev_remediation_pilot import fault_assertion
from replay_bgp_calibration import canonical_prefix_ids


def finish(out, rows):
    for row in rows:
        if row['kind'] == 'faults':
            row.update(fault_assertion(json.loads(Path(row['new_result']).read_text()), row['target']))
    refs = [r for r in rows if r['kind'] == 'references']
    negatives = [r for r in rows if r['kind'] == 'faults']
    ready = len(refs) == 8 and len(negatives) == 8 and all(r['status'] == 'pass' for r in refs) and all(r['assertion_pass'] for r in negatives)
    dump(out/'faults/summary-verified.json', {'split': 'dev', 'coverage': ['syntax', 'batfish', 'lab'],
         'entries': negatives, 'all_assertions_pass': len(negatives) == 8 and all(r['assertion_pass'] for r in negatives)})
    dump(out/'summary.json', {'version': ADAPTER_VERSION, 'dev_readiness': ready,
         'scope': 'Batfish regrade with exact-config saved lab evidence; no new model or lab',
         'reference_pass': sum(r['status'] == 'pass' for r in refs),
         'fault_assertions_pass': sum(r['assertion_pass'] for r in negatives),
         'candidate_counts': dict(Counter(r['status'] for r in rows if r['kind'] == 'candidates')),
         'records': rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--summarize', action='store_true', help='Finalize existing 42 results only; no new tool calls')
    args = parser.parse_args()
    with acquire(ROOT):
        if args.summarize:
            rows = json.loads((args.out/'progress.json').read_text())
            assert len(rows) == 42 and not (args.out/'summary.json').exists()
            finish(args.out, rows)
            return
        calibration = ROOT/'runs/acceptance-20261114/ebgp-parity-v3-canonical/summary.json'
        cert = json.loads(calibration.read_text())
        assert cert['calibrated'] and cert['current_adapter_sha256'] == sha(ROOT/'src/a1_intent_routing/batfish.py')
        parent = ROOT/'runs/dev-remediation-20261114-01/lab-replay-v4-02'
        plan = json.loads((parent/'plan.json').read_text())
        for key in ('code_hashes', 'protected_hashes'):
            for name, expected in plan[key].items():
                if name != 'src/a1_intent_routing/batfish.py':
                    assert sha(ROOT/name) == expected, 'Uncalibrated dependency change: '+name
        source = ROOT/'results/dev-remediation-20261114/full-replay-summary.json'
        original = json.loads(source.read_text())
        for name, expected in original['source_sha256'].items():
            assert sha(name) == expected
        faults = json.loads((parent/'faults/summary.json').read_text())
        entries = []
        for entry in faults['entries']:
            cid = entry['case_id']
            entries.extend([{'kind': 'references', 'case_id': cid, 'label': cid, 'result': str(parent/'references'/cid/'result.json')},
                            {'kind': 'faults', 'case_id': cid, 'label': cid, 'target': entry['target'], 'result': str(parent/'faults'/cid/'evaluation/result.json')}])
        entries.extend([dict(r, kind='candidates', label=r['label']+'-'+r['round']) for r in original['records']])
        assert len(entries) == 42
        args.out.mkdir(parents=True, exist_ok=False)
        dump(args.out/'plan.json', {'version': ADAPTER_VERSION, 'calibration_sha256': sha(calibration),
             'entries': entries, 'scope': 'exactly 42 existing dev results; replace only Batfish observation, preserve all old results'})
        manifest = json.loads((ROOT/'data/benchmark/manifest.json').read_text())
        rows = []
        for entry in entries:
            path = Path(entry['result'])
            old = json.loads(path.read_text())
            out = args.out/entry['kind']/entry['label']
            out.mkdir(parents=True)
            reports = deepcopy([r for r in old['reports'] if r['tool'] != 'batfish_verifier'])
            has_lab = any(r['tool'] == 'lab_ping_tester' for r in reports)
            if has_lab:
                configs = {p.stem: p for p in (path.parent/'configs').glob('*.conf')}
                assert configs
                public, _, topology, _ = load_public(ROOT, entry['case_id'], 'dev')
                directory = ROOT/next(e['path'] for e in manifest['entries'] if e['case_id'] == entry['case_id'])
                raw = json.loads((directory/'oracle.json').read_text())
                oracle = CaseOracle.from_dict({k:v for k,v in raw.items() if k != 'prefix_checks'}, topology)
                reports.append(verify(topology, oracle, configs, out/'batfish', public_spec=public['specification'], prefix_checks=raw.get('prefix_checks', [])))
                canonical_prefix_ids(reports[-1])
                result = combine(reports)
            else:
                result = deepcopy(old)  # syntax/scope gate failure, not a retried generation
            result.update(case_id=entry['case_id'], split='dev')
            result['regrade'] = {'version': ADAPTER_VERSION, 'parent': str(path), 'parent_sha256': sha(path),
                                 'lab_reused_not_rerun': has_lab, 'model_calls': 0}
            dump(out/'result.json', result)
            row = dict(entry, before_status=old['status'], status=result['status'], new_result=str((out/'result.json').resolve()),
                       disagreements=len(result.get('disagreements', [])), bf_requeried=has_lab)
            if entry['kind'] == 'faults':
                row.update(fault_assertion(result, entry['target']))
            rows.append(row)
            dump(args.out/'progress.json', rows)
            print(entry['kind'], entry['label'], old['status'], '->', result['status'], flush=True)
        finish(args.out, rows)


if __name__ == '__main__':
    main()
