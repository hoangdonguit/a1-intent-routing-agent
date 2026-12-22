"""Finalize one-call diagnostic from saved evidence only; never generate/retry."""
from pathlib import Path
import sys,json,time
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import diagnose_evidence_v5 as engine
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.bgp_public_precheck_v3 import audit,PROFILE


def finalize():
    engine.check();out=engine.OUT
    with acquire(ROOT):
        if (out/'summary.json').exists():return engine.read(out/'summary.json')
        started=engine.read(out/'started.json');raw=out/'raw-response.json'
        body=engine.read(raw) if raw.exists() and raw.stat().st_size else None
        metrics,missing=metric_snapshot(body or {})
        result={'status':'environment_error','gate':'diagnostic_interrupted_or_controller_failure',
            'calls':1,'full_verified_pass':False,'lab_run':False,'primary_updated':False,
            'metrics':metrics,'metrics_unavailable':missing,'http_seconds':None,
            'elapsed_wall_since_started_seconds':(time.time_ns()-started['at_ns'])/1e9,
            'reports':[],'errors':[{'tool':'diagnostic_controller','observed':(out/'launch.log').read_text()[-3500:]}],
            'generation_retry':False,'finalized_from_saved_evidence':True}
        # Preserve an already-computed Batfish dict if controller serialization
        # failed after verification. Never rerun to select another verdict.
        bf=out/'batfish/report.json';syntax=out/'syntax/syntax-result.json'
        if body and bf.exists() and syntax.exists() and (out/'ir.json').exists():
            public,_,topology,base=engine.runner.common.load_public(ROOT,engine.CID,'dev')
            files={n:out/'configs'/(n+'.conf') for n in base}
            reports=[engine.read(syntax),check_protocols(topology,files,public['specification']['allowed_protocols'],fixed_asns=public['specification']['bgp']['asns']),
                audit(engine.read(out/'ir.json'),public,topology,profile=PROFILE),engine.read(bf)]
            statuses=[r['status'] for r in reports]
            result.update(reports=reports,status='fail' if 'fail' in statuses and 'environment_error' not in statuses else 'environment_error',
                gate='offline_saved_reports_require_lab' if all(s=='pass' for s in statuses) else 'offline_saved_reports',
                errors=[dict(e,tool=r['tool']) for r in reports for e in r.get('errors',[])],
                controller_error_retained=str(out/'launch.log'))
        engine.save(out/'summary.json',result);return result

if __name__=='__main__':
    r=finalize();print(json.dumps({k:v for k,v in r.items() if k not in ('reports','errors')},ensure_ascii=False,indent=2))
