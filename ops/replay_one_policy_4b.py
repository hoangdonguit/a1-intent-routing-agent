"""Full native verification of the saved4B initial and localised policy repair."""
from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import replay_projection_diagnostics as engine
import probe_compact_feedback as probe
from a1_intent_routing import bgp_policy_table_update as tables,single_policy_update as single
from a1_intent_routing.bgp_plan import unique_json
OUT=ROOT/'runs/bgp02-one-policy-native-20261125-01'
CID='dev_ebgp_prefix_02'
SOURCES=[('initial','runs/bgp02-fresh-tables-4b-20261124-01',tables),
         ('localized-repair','runs/bgp02-one-policy-4b-20261125-01',single)]


def prepare():
    if OUT.exists():raise RuntimeError('Preserve prior native run')
    entries=[];files=engine.common.source_hashes()
    for label,directory,codec in SOURCES:
        source=ROOT/directory;probe.OUT=source;plan=probe.checked();d=source/CID
        result=engine.common.read(d/'summary.json')
        if not all(result.get(k)=='pass' for k in ['syntax_status','scope_status']):raise RuntimeError('Syntax/scope not passed')
        if label=='localized-repair' and result.get('batfish_status')!='pass':raise RuntimeError('Require offline BF pass for this replay')
        raw=unique_json(engine.common.read(d/'raw-response.json')['message']['content']);wire=engine.common.read(d/'wire.json')
        if raw!=wire:raise RuntimeError('Model/raw wire differs')
        parent=engine.common.read(ROOT/plan['parents'][CID]/'ir.json');candidate=codec.apply(parent,wire)
        _,_,_,base=engine.common.load_public(ROOT,CID,'dev');configs=codec.render(candidate,base)
        if candidate!=engine.common.read(d/'ir.json') or configs!={p.stem:p.read_text() for p in (d/'configs').glob('*.conf')}:
            raise RuntimeError('Model/IR/FRR provenance mismatch')
        entries.append({'id':label,'case_id':CID,'configs':str((d/'configs').relative_to(ROOT))})
        files.update({str(p.relative_to(ROOT)):engine.common.sha(p) for p in source.rglob('*') if p.is_file()})
    skipped=ROOT/'runs/bgp02-fresh-4b-repair-20261124-01'/CID
    first=ROOT/SOURCES[0][1]/CID
    if {p.stem:p.read_text() for p in (skipped/'configs').glob('*.conf')}!={p.stem:p.read_text() for p in (first/'configs').glob('*.conf')}:
        raise RuntimeError('Intermediate candidate is not byte-identical; review scope before proceeding')
    for p in [Path(__file__),ROOT/'ops/replay_projection_diagnostics.py',ROOT/'ops/run_one_policy_4b_lab.sh',skipped/'summary.json']:
        files[str(p.relative_to(ROOT))]=engine.common.sha(p)
    OUT.mkdir();engine.common.save(OUT/'plan.json',{'version':'one-policy-4b-native-v1','scope':'2saved candidates,0generation; staged diagnostic,not a frozen A2comparison',
        'entries':entries,'files':files,'intermediate_noop':'byte-identical intermediate retained, not replayed twice'})
    (OUT/'plan.sha256').write_text(engine.common.sha(OUT/'plan.json')+'\n')
    engine.common.save(OUT/'state.json',{'completed':{},'restore':{'status':'not_run'}})
    print('Prepared initial+localized repair, raw→IR→FRR verified,0generation.')


if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else ''
    if action=='prepare':prepare()
    else:
        engine.OUT=OUT
        if action=='check':engine.checked();print('4Bnative replay hashes verified;0generation')
        elif action=='stop':(OUT/'STOP').touch()
        elif action=='status':print((OUT/'state.json').read_text())
        elif action in ('run','resume'):
            if action=='resume':
                engine.checked()
                if os.geteuid()!=0:raise RuntimeError('Terminal sudo required')
                (OUT/'STOP').unlink(missing_ok=True)
            engine.run()
        else:raise SystemExit('Use prepare/check/run/resume/status/stop')
