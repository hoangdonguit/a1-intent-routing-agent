"""One native replay of the saved diagnostic, only after all offline gates pass."""
from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import replay_projection_diagnostics as engine
import diagnose_observed_bgp_objects as source
from a1_intent_routing.bgp_plan import unique_json
OUT=ROOT/'runs/observed-bgp-object-native-20261206-01'


def prepare():
    source.check();result=source.read(source.OUT/'summary.json')
    tools={r['tool']:r['status'] for r in result.get('reports',[])}
    if not all(tools.get(t)=='pass' for t in ('syntax_checker','protocol_scope','bgp_public_precheck','batfish_verifier')):
        raise RuntimeError('Offline gates not all pass; keep negative result, no native replay prepared')
    raw=unique_json(source.read(source.OUT/'raw-response.json')['message']['content'])
    candidate=source.codec.apply(source.read(source.SOURCE/'ir.json'),raw)
    _,_,_,base=source.runner.common.load_public(ROOT,source.CID,'dev')
    configs=source.codec.render(candidate,base)
    if candidate!=source.read(source.OUT/'ir.json') or configs!={p.stem:p.read_text() for p in (source.OUT/'configs').glob('*.conf')}:
        raise RuntimeError('Raw model -> IR -> FRR provenance mismatch')
    if OUT.exists():raise RuntimeError('Preserve replay output')
    paths=[p for p in source.OUT.rglob('*') if p.is_file()]
    paths += [Path(__file__),ROOT/'ops/replay_projection_diagnostics.py']
    files=engine.common.source_hashes();files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in paths})
    OUT.mkdir();engine.common.save(OUT/'plan.json',{'version':'observed-object-repair-native-v1','scope':'one saved model candidate,0generation,not benchmark score',
        'entries':[{'id':'observed-object-repair','case_id':source.CID,'configs':str((source.OUT/'configs').relative_to(ROOT))}], 'files':files})
    (OUT/'plan.sha256').write_text(engine.common.sha(OUT/'plan.json')+'\n')
    engine.common.save(OUT/'state.json',{'completed':{},'restore':{'status':'not_run'}})
    print('Prepared one source-verified native replay;0generation.')

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'check';engine.OUT=OUT
    if action=='prepare':prepare()
    elif action=='check':engine.checked();print('Native replay hashes verified;0generation')
    elif action=='run':engine.run()
    elif action=='status':print((OUT/'state.json').read_text())
    else:raise SystemExit('prepare/check/run/status')
