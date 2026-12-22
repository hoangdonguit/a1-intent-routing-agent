"""Frozen dev-only B1/A1/A2, 8 cases x 3 repeats; root execution in Terminal."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import run_benchmark as runner

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'runs/acceptance-20261114/dev-agents-v3'
READINESS = ROOT/'runs/acceptance-20261114/dev-regrade-v3-canonical'
FREEZE = ROOT/'runs/acceptance-20261114/dev-agents-v3-freeze.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    runner.SETTINGS = deepcopy(runner.SETTINGS)
    runner.SETTINGS['options']['num_ctx'] = 12288
    runner.SETTINGS['kv_estimate'].update(context=12288, estimated_kv_bytes=1811939328)
    command = ['--split', 'dev', '--method', 'B1', 'A1', 'A2', '--repeat', '3',
               '--input-mode', 'vietnamese', '--prompt-version', 'frr-system-v1',
               '--output-budget', '3072', '--reference-evidence', str(READINESS/'references'),
               '--fault-evidence', str(READINESS/'faults/summary-verified.json'), '--out', str(OUT)]
    if args.action == 'prepare':
        assert not FREEZE.exists() and not OUT.exists(), 'Preserve existing run; no overwrite'
        readiness = json.loads((READINESS/'summary.json').read_text())
        assert readiness['dev_readiness'] and readiness['reference_pass'] == readiness['fault_assertions_pass'] == 8
        sys.argv = ['run_benchmark', *command, '--manifest-only']
        assert runner.main() == 0
        manifest = json.loads((OUT/'manifest.json').read_text())
        assert len(manifest['cases']) == 8 and manifest['repeats'] == 3
        evidence = [*READINESS.rglob('result.json'), READINESS/'summary.json', READINESS/'faults/summary-verified.json',
                    ROOT/'runs/acceptance-20261114/ebgp-parity-v3-canonical/summary.json']
        frozen = {'scope': 'dev diagnostic, not official re-evaluation; 72 trajectories, at most312model calls',
                  'comparison': 'same input/model/v1 initial prompt/options; A1/A2 differ only feedback',
                  'rationale': 'v3 verifier calibrated on dev; context12288/output3072 from observed output/context limits; not a single-factor causal comparison to primary',
                  'manifest_sha256': sha(OUT/'manifest.json'), 'hashes': manifest['hashes'],
                  'evidence_sha256': {str(p): sha(p) for p in evidence}, 'index_sha256': sha(ROOT/'.git/index')}
        FREEZE.write_text(json.dumps(frozen, indent=2)+'\n')
    frozen = json.loads(FREEZE.read_text())
    assert sha(OUT/'manifest.json') == frozen['manifest_sha256']
    assert sha(ROOT/'.git/index') == frozen['index_sha256']
    for path, expected in frozen['hashes'].items():
        assert sha(ROOT/path) == expected, 'Frozen source drift: '+path
    for path, expected in frozen['evidence_sha256'].items():
        assert sha(path) == expected, 'Readiness evidence drift: '+path
    print('72 dev trajectories; same initial settings; B1 one call; A1/A2 max5repairs; no eval', flush=True)
    if args.action != 'run':
        print('Frozen sources/evidence verified; no model generation')
        return 0
    runner.v.lab.require_root()
    sys.argv = ['run_benchmark', *command, '--resume']
    return runner.main()


if __name__ == '__main__':
    raise SystemExit(main())
