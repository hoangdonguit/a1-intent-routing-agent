"""Exactly2 new saved-parent diagnostics; originals and model settings unchanged."""
from pathlib import Path
import sys
import probe_compact_feedback as engine
from a1_intent_routing.compact_feedback_v3 import payload,VERSION

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    engine.OUT=engine.ROOT/'runs/compact-feedback-v3-dev-20261124-01'
    engine.payload=payload;engine.VERSION=VERSION
    if action=='prepare':
        engine.prepare()
        path=engine.OUT/'manifest.json';plan=engine.common.read(path)
        plan['files'][str(Path(__file__).resolve().relative_to(engine.ROOT))]=engine.common.sha(Path(__file__))
        plan['files']['src/a1_intent_routing/compact_feedback_v3.py']=engine.common.sha(engine.ROOT/'src/a1_intent_routing/compact_feedback_v3.py')
        engine.common.save(path,plan);(engine.OUT/'manifest.sha256').write_text(engine.common.sha(path)+'\n')
    elif action=='check':engine.checked();print('v3diagnostic hashes verified; zero generation.')
    elif action=='run' and len(sys.argv)==4 and sys.argv[2]=='--case' and sys.argv[3] in engine.CASES:
        engine.run(sys.argv[3])
    else:raise SystemExit('Use prepare/check/run --case dev_ebgp_prefix_01 or02')
