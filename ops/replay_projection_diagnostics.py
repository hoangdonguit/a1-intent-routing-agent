"""Root-only native calibration of4 predeclared parser controls and valid BGP probes."""
import argparse
from pathlib import Path
import os
import signal
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops'),str(ROOT/'scripts')]
import run_dev_hybrid as common
import benchmark_evaluator
from a1_intent_routing.bgp_hybrid_eval import evaluate as bgp_evaluate
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/feedback-projection-native-20261124-01'


def checked():
    manifest=common.read(OUT/'plan.json')
    if common.sha(OUT/'plan.json')!=(OUT/'plan.sha256').read_text().strip():raise RuntimeError('Plan drift')
    for name,h in manifest['files'].items():
        if common.sha(ROOT/name)!=h:raise RuntimeError('Source/input drift: '+name)
    common.checked(True)
    return manifest


def prepare():
    if OUT.exists():raise RuntimeError('Preserve previous replay')
    controls=ROOT/'runs/ospf-interface-projection-controls-20261124-01'
    if not common.read(controls/'summary.json')['all_assertions_pass']:raise RuntimeError('Offline calibration not passed')
    entries=[]
    for label in ['model_original','reference_router_first']:
        for kind in ['source','projected']:
            entries.append({'id':label+'--'+kind,'case_id':'dev_ospf_01',
                'configs':str((controls/label/kind).relative_to(ROOT)),
                'expected_lab':'fail' if label=='model_original' else 'pass',
                'expected_batfish':('environment_error' if kind=='source' else
                                    'fail' if label=='model_original' else 'pass')})
    diagnostics=ROOT/'runs/compact-feedback-v3-dev-20261124-01';skipped=[]
    import probe_compact_feedback as probe
    probe.OUT=diagnostics
    diagnostic_plan=probe.checked()
    for cid in ['dev_ebgp_prefix_01','dev_ebgp_prefix_02']:
        d=diagnostics/cid;result=common.read(d/'summary.json')
        if all(result.get(k)=='pass' for k in ['syntax_status','scope_status']) and result.get('network_decisions_changed'):
            from a1_intent_routing.bgp_plan import unique_json
            wire=unique_json(common.read(d/'raw-response.json')['message']['content'])
            if wire!=common.read(d/'wire.json'):raise RuntimeError('Wire differs from raw model response')
            _,_,_,base=common.load_public(ROOT,cid,'dev')
            parent=common.read(ROOT/diagnostic_plan['parents'][cid]/'ir.json')
            generated,configs=common.contract.materialize(wire,base,base,parent,True)
            if generated!=common.read(d/'ir.json') or configs!={p.stem:p.read_text() for p in (d/'configs').glob('*.conf')}:
                raise RuntimeError('Model materialization provenance mismatch')
            entries.append({'id':cid+'--v3','case_id':cid,'configs':str((d/'configs').relative_to(ROOT))})
        else:skipped.append({'case_id':cid,'reason':result,'no_replay':'invalid or unchanged, retained'})
    files=common.source_hashes();files[str(Path(__file__).resolve().relative_to(ROOT))]=common.sha(Path(__file__))
    files['ops/run_projection_diagnostics.sh']=common.sha(ROOT/'ops/run_projection_diagnostics.sh')
    for directory in [controls,diagnostics]:
        files.update({str(p.relative_to(ROOT)):common.sha(p) for p in directory.rglob('*') if p.is_file()})
    OUT.mkdir();common.save(OUT/'plan.json',{'version':'projection-native-calibration-v1','entries':entries,'skipped':skipped,
        'files':files,'scope':'independent controls and new diagnostics only,0generation,no historical verdict updates'})
    (OUT/'plan.sha256').write_text(common.sha(OUT/'plan.json')+'\n')
    common.save(OUT/'state.json',{'completed':{},'restore':{'status':'not_run'}})
    print('Prepared',len(entries),'native evaluations; skipped invalid/unchanged',len(skipped))


def run():
    plan=checked()
    if os.geteuid()!=0:raise RuntimeError('Terminal sudo required')
    with acquire(ROOT):
        state=common.read(OUT/'state.json')
        if state.get('inflight'):raise RuntimeError('Interrupted operation retained, audit before retry')
        if state['restore']['status']=='environment_error':raise RuntimeError('Review failed restore')
        session=OUT/('session-'+str(time.time_ns()));session.mkdir()
        for sig in [signal.SIGINT,signal.SIGTERM]:signal.signal(sig,lambda *unused:(OUT/'STOP').touch())
        try:
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
            for entry in plan['entries']:
                key=entry['id']
                if key in state['completed']:continue
                if (OUT/'STOP').exists():break
                state['inflight']=key;common.save(OUT/'state.json',state)
                target=session/key
                if 'ebgp_prefix' in entry['case_id']:result=bgp_evaluate(ROOT,entry['case_id'],ROOT/entry['configs'],target)
                else:result=benchmark_evaluator.evaluate(entry['case_id'],'dev',ROOT/entry['configs'],target)
                tools={r['tool']:r['status'] for r in result.get('reports',[])}
                calibration=None
                if 'expected_lab' in entry:
                    expected_status=('environment_error' if entry['expected_batfish']=='environment_error'
                                     else 'fail' if entry['expected_lab']=='fail' else 'pass')
                    calibration=(tools.get('syntax_checker')=='pass' and tools.get('protocol_scope')=='pass' and
                        tools.get('lab_ping_tester')==entry['expected_lab'] and
                        tools.get('batfish_verifier')==entry['expected_batfish'] and
                        result['status']==expected_status and not result.get('disagreements'))
                state['completed'][key]={'status':result['status'],'tools':tools,'calibration_assertion':calibration,'result':str(target/'result.json')}
                state.pop('inflight');common.save(OUT/'state.json',state)
                print(key,result['status'],'calibration',calibration,flush=True)
                if calibration is False or (calibration is None and result['status']=='environment_error'):break
        finally:
            try:
                with (session/'restore.log').open('x') as log:
                    for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                        subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
                state['restore']={'status':'pass','session':str(session)}
            except Exception as exc:state['restore']={'status':'environment_error','error':str(exc)}
            common.save(OUT/'state.json',state)


if __name__=='__main__':
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('action',choices=['prepare','check','run','resume','status','stop'])
    action=parser.parse_args().action
    if action=='prepare':prepare()
    elif action=='check':checked();print('Replay hashes verified;0generation.')
    elif action=='status':print((OUT/'state.json').read_text())
    elif action=='stop':(OUT/'STOP').touch()
    else:
        if action=='resume':
            checked()
            if os.geteuid()!=0:raise RuntimeError('Terminal sudo required')
            (OUT/'STOP').unlink(missing_ok=True)
        run()
