"""Full grader for one literal model rule-edit result; no new generation."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import replay_bgp_actions as replay
from a1_intent_routing.bgp_rule_edit import apply
from a1_intent_routing.bgp_inline_compiler_v3 import render, COMPILER_VERSION
from a1_intent_routing.bgp_hybrid_eval import dump

SOURCE = ROOT / 'runs/bgp-rule-repair-20261124-01'
OUT = ROOT / 'runs/bgp-rule-full-lab-20261124-01'


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'resume', 'stop', 'status'])
    args = parser.parse_args()
    replay.probe.OUT = SOURCE
    replay.apply = apply
    replay.render = render
    replay.OUT = OUT
    replay.lab.OUT = OUT
    if args.action == 'prepare':
        source = json.loads((SOURCE / 'plan.json').read_text())
        if source['compiler_version'] != COMPILER_VERSION:
            raise RuntimeError('Unexpected compiler provenance')
        replay.prepare()
        path = OUT / 'plan.json'
        plan = json.loads(path.read_text())
        plan.update(version='bgp-peer-rule-full-grader-v1', compiler_version=COMPILER_VERSION)
        for p in [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_rule_edit.py']:
            plan['files'][str(p.relative_to(ROOT))] = replay.probe.pair.sha(p)
        dump(path, plan)
        (OUT / 'plan.sha256').write_text(replay.probe.pair.sha(path) + '\n')
    elif args.action == 'check':
        replay.lab.checked()
        print('Raw model rule edits, materialization/configs and grader hashes verified.')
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
