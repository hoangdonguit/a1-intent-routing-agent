"""New native-import replay directory; preserve the previous lab run verbatim."""
import json
from pathlib import Path
import sys
import replay_bgp_inline as engine

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'runs/bgp-native-import-full-lab-20261122-01'
SOURCE = ROOT / 'runs/bgp-native-import-repair-20261122-01'


def main():
    engine.OUT = OUT
    engine.SOURCE = SOURCE
    engine.main()
    if len(sys.argv) > 1 and sys.argv[1] == 'prepare':
        path = OUT / 'plan.json'
        plan = json.loads(path.read_text())
        plan['version'] = 'bgp-native-import-full-grader-v1'
        plan['files'][str(Path(__file__).resolve().relative_to(ROOT))] = engine.replay.probe.pair.sha(Path(__file__))
        engine.dump(path, plan)
        (OUT / 'plan.sha256').write_text(engine.replay.probe.pair.sha(path) + '\n')


if __name__ == '__main__':
    main()
