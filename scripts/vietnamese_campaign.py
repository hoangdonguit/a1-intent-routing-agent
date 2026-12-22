"""Independent Vietnamese operational freeze and no-generation readiness gate."""
import argparse
import hashlib
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.agent import save
import run_benchmark as runner
from replay_dev_env_audit import check_other_runners

FREEZE = ROOT/'runs/evaluation-vietnamese-freeze-20261113-02'
OUTPUT = ROOT/'runs/evaluation-official-vietnamese-independent-02'
PARENT = ROOT/'runs/evaluation-evaluator-operational-freeze-20261112-02/vietnamese-manifest/manifest.json'
ARGS = ['--split','evaluation','--method','B1','A1','A2','--input-mode','vietnamese','--repeat','3','--prompt-version','frr-system-v1','--output-budget','2048','--reference-evidence','runs/evaluation-controls-official-01/references','--fault-evidence','runs/evaluation-controls-official-01/faults/summary.json','--out',str(OUTPUT)]

def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def invoke(extra):
    subprocess.run([sys.executable, str(ROOT/'scripts/run_benchmark.py'), *ARGS, *extra], check=True, timeout=60)

def evidence():
    controls = ROOT/'runs/evaluation-controls-official-01'
    assert read(controls/'summary.json')['status'] == 'completed'
    old = read(controls/'manifest.json')
    parity = read(ROOT/'runs/evaluation-peering-parity-20261112-01/parity-audit.json')
    assert parity['no_live_controls_required'] is True
    parity_hashes = read(ROOT/'runs/evaluation-peering-parity-20261112-01/snapshot.json')['hashes']
    # Operational helpers may change; all grader, lab and protected inputs must match.
    checked = {}
    for group in ('protected_hashes','code_hashes'):
        for name, digest in old[group].items():
            p = Path(name) if Path(name).is_absolute() else ROOT/name
            rel = str(p.relative_to(ROOT))
            if rel.startswith(('data/benchmark/','topologies/','configs/','prompts/','labs/')) or rel in {
                'scripts/benchmark_evaluator.py','scripts/benchmark_lab.py','scripts/benchmark_faults.py',
                'scripts/lab.py','scripts/six_lab.py','scripts/capture_icmp.py'} or rel.startswith('src/'):
                if rel in parity['changed_files']:
                    digest = parity_hashes[rel]
                assert sha(p) == digest, 'Control hash mismatch: '+rel
                checked[rel] = digest
    refs = sorted((controls/'references').glob('*/result.json'))
    assert len(refs) == 24
    for p in refs:
        r = read(p)
        assert r['status'] == 'pass'
        assert {'syntax_checker','batfish_verifier','lab_ping_tester'} <= {x['tool'] for x in r['reports']}
    f = read(controls/'faults/summary.json')
    assert f['all_assertions_pass'] and len(f['entries']) == 24
    guard = read(ROOT/'results/evaluator-resolution-20261113/guard-live-review.json')
    assert guard['status'] == 'verified_pass'
    plan = read(ROOT/'runs/benchmark-guard-preparation-20261113-02/plan.json')
    for name, digest in plan['code_hashes'].items():
        p = Path(name) if Path(name).is_absolute() else ROOT/name
        if p.name in {'run_benchmark.py','evaluator_health.py','batfish_health.py'}:
            assert sha(p) == digest, 'Live guard source changed: '+name
    return {'control_hashes':checked,'evidence_hashes':{str(p.relative_to(ROOT)):sha(p) for p in [*refs,controls/'faults/summary.json',ROOT/'results/evaluator-resolution-20261113/guard-live-review.json']}}

def validate_manifest(m):
    old = read(PARENT)
    assert len(m['cases']) == 24 and m['methods'] == ['B1','A1','A2'] and m['repeats'] == 3
    assert m['input_mode'] == 'vietnamese' and m['prompt_selection']['version'] == 'frr-system-v1'
    assert m['settings']['options']['num_predict'] == 2048 and m['settings']['options']['num_ctx'] == 8192
    for field in m.keys()-{'hashes'}:
        assert m[field] == old[field], 'Frozen experiment field changed: '+field
    return {k:{'old':old['hashes'].get(k),'new':v} for k,v in m['hashes'].items() if old['hashes'].get(k)!=v}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','run','verify']);a=p.parse_args()
    os.chdir(ROOT)
    if a.action == 'prepare':
        assert not FREEZE.exists() and not OUTPUT.exists()
        ev=evidence();invoke(['--manifest-only']);m=read(OUTPUT/'manifest.json');delta=validate_manifest(m)
        FREEZE.mkdir()
        save(FREEZE/'freeze.json',{'status':'PREPARED_PENDING_ROOT_PREFLIGHT','parent':str(PARENT),'decision':'User 2026-11-13: structured and Vietnamese independent; replace zero structured environment_error gate with Vietnamese readiness. Grader/oracle/status/coverage/disagreement unchanged. No recovery76 authorized.', 'manifest_sha256':sha(OUTPUT/'manifest.json'),'source_delta':delta,'evidence':ev,'index_sha256':sha(ROOT/'.git/index'),'expected_trials':216})
        print(FREEZE);return 0
    frozen=read(FREEZE/'freeze.json');assert sha(OUTPUT/'manifest.json')==frozen['manifest_sha256']
    if a.action == 'verify':
        m=read(OUTPUT/'manifest.json');rows=[read(f) for f in OUTPUT.glob('evaluation_*/summary.json')]
        expected={(c,method,r) for c in m['cases'] for method in m['methods'] for r in range(3)}
        actual={(r['case_id'],r['method'],r['repeat']) for r in rows}
        assert len(actual)==len(rows) and actual<=expected
        counts={method:{s:sum(r['method']==method and r['status']==s for r in rows) for s in ('pass','fail','environment_error')} for method in m['methods']}
        restore=read(OUTPUT/'restore.json') if (OUTPUT/'restore.json').exists() else None
        restored=bool(restore and isinstance(restore.get('restored'),str) and read(Path(restore['restored'])/'summary.json')['status']=='pass')
        save(FREEZE/'completion.json',{'completed':len(rows),'expected':216,'counts':counts,'restore_pass':restored,'complete':actual==expected and restored})
        print(read(FREEZE/'completion.json'));return 0 if actual==expected and restored else 2
    assert os.geteuid()==0, 'Root preflight required; no model called'
    assert sys.executable == str(ROOT/'runs/batfish-venv/bin/python')
    check_other_runners()
    with acquire(ROOT):
        assert sha(ROOT/'.git/index')==frozen['index_sha256']
        assert evidence()==frozen['evidence']
        invoke(['--resume','--manifest-only'])
        pre=FREEZE/f'preflight-{time.time_ns()}';pre.mkdir()
        try:
            from batfish_health import query
            report=query(pre,read(ROOT/'configs/batfish.json'));save(pre/'batfish.json',report)
            runner.pilot.check_model(runner.OllamaClient(runner.SETTINGS['endpoint']),pre)
            template=read(pre/'model-preflight.json')['show']['template']
            assert hashlib.sha256(template.encode()).hexdigest()==read(ROOT/'configs/tokenizer.json')['ollama_template_sha256']
            save(pre/'decision.json',{'status':'READY','model_calls':0,'batfish':report})
        except Exception as exc:
            save(pre/'decision.json',{'status':'BLOCKED','first_error':str(exc),'model_calls':0});raise
    # Main runner reacquires the same nonblocking lab lock before any synthesis.
    sys.argv=['run_benchmark',*ARGS,'--resume']
    stop = [False]
    def request_stop(signum, frame):
        stop[0] = True
        print('Stop requested: finish current trial, then restore; no next trial', flush=True)
    signal.signal(signal.SIGINT, request_stop)
    original = runner.require_batfish
    def boundary(*args, **kwargs):
        if stop[0]:
            raise KeyboardInterrupt('Operator stop before next trial')
        return original(*args, **kwargs)
    runner.require_batfish = boundary
    try:
        return runner.main()
    except KeyboardInterrupt:
        return 130

if __name__=='__main__':sys.exit(main())
