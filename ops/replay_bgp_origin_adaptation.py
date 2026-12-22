"""Full grader for a scoped model adaptation, only after Batfish PASS."""
import json
from pathlib import Path
import sys
import replay_bgp_rule as engine
from a1_intent_routing.bgp_coverage_advisory import nonorigin_signature

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'runs/bgp-origin-adaptation-20261124-01'
OUT = ROOT / 'runs/bgp-origin-adaptation-full-lab-20261124-01'


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else None
    if action == 'prepare':
        summary = json.loads((SOURCE / 'summary.json').read_text())
        if summary.get('origin_scope_status') != 'pass' or summary.get('batfish_status') != 'pass':
            raise RuntimeError('Require protected scope and actual Batfish PASS before lab')
        before = json.loads((SOURCE / 'plan.json').read_text())['parent']
        after = json.loads((SOURCE / 'ir.json').read_text())
        if nonorigin_signature(before) != nonorigin_signature(after):
            raise RuntimeError('Protected decisions changed')
    engine.SOURCE = SOURCE
    engine.OUT = OUT
    engine.main()
    if action == 'prepare':
        path = OUT / 'plan.json'
        plan = json.loads(path.read_text())
        plan['version'] = 'bgp-scoped-origin-full-grader-v1'
        for p in [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_origin_adaptation.py']:
            plan['files'][str(p.relative_to(ROOT))] = engine.replay.probe.pair.sha(p)
        engine.dump(path, plan)
        (OUT / 'plan.sha256').write_text(engine.replay.probe.pair.sha(path) + '\n')


if __name__ == '__main__':
    main()
