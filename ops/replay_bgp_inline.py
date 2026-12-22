"""Literal full-grader replay for the compiler-v2 inline-policy candidate."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import replay_bgp_actions as replay
from a1_intent_routing.bgp_inline_compiler_v3 import apply, render, COMPILER_VERSION
from a1_intent_routing.bgp_inline_fields import apply as field_apply, VERSION as FIELD_VERSION
from a1_intent_routing.bgp_hybrid_eval import dump

SOURCE = ROOT / 'runs/bgp-inline-address-field-repair-20261122-01'
OUT = ROOT / 'runs/bgp-inline-full-lab-20261122-01'


def main():
    global SOURCE
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'resume', 'stop', 'status'])
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    if args.source:
        SOURCE = args.source.resolve()
    elif (OUT / 'plan.json').exists():
        SOURCE = Path(json.loads((OUT / 'plan.json').read_text())['source_probe'])
    replay.probe.OUT = SOURCE
    replay.apply = lambda parent, wire: field_apply(parent, wire) if wire.get('version') == FIELD_VERSION else apply(parent, wire)
    replay.render = render
    replay.OUT = OUT
    replay.lab.OUT = OUT
    if args.action == 'prepare':
        source = json.loads((SOURCE / 'plan.json').read_text())
        if source.get('compiler_version') != COMPILER_VERSION:
            raise RuntimeError('Expected explicit compiler-v3 provenance')
        replay.prepare()
        path = OUT / 'plan.json'
        plan = json.loads(path.read_text())
        plan['version'] = 'bgp-inline-full-grader-v3'
        plan['compiler_version'] = COMPILER_VERSION
        for p in [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_inline_compiler_v3.py', ROOT / 'src/a1_intent_routing/bgp_inline_fields.py']:
            plan['files'][str(p.relative_to(ROOT))] = replay.probe.pair.sha(p)
        dump(path, plan)
        (OUT / 'plan.sha256').write_text(replay.probe.pair.sha(path) + '\n')
    elif args.action == 'check':
        replay.lab.checked()
        print('Compiler-v3 literal raw output/materialization and full grader hashes verified.')
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
    elif args.action == 'status':
        print((OUT / 'state.json').read_text())
    else:
        if args.action == 'resume':
            (OUT / 'STOP').unlink(missing_ok=True)
        replay.lab.run()


if __name__ == '__main__':
    main()
