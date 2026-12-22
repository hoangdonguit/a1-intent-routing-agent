"""Real lab calibration for explicit compiler controls and chronological dev endpoints."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'ops'))
from dev_remediation_pilot import read,save,sha,fault_assertion
from benchmark_evaluator import evaluate,v
from run_dev_readiness import source_files,reference_assertion
from run_routing_remediation_lab import health_under_lock
from a1_intent_routing.bgp_canonical import canonicalize,VERSION
from a1_intent_routing.run_lock import acquire
CAL=ROOT/'runs/bgp-compiler-dev-20261118'
SOURCE=ROOT/'runs/bgp-causal-repairs-20261118'
OUT=ROOT/'runs/bgp-compiler-lab-20261118'


def verify_transform(raw,compiled):
    original={p.name for p in raw.glob('*.conf')};materialized={p.name for p in compiled.glob('*.conf')}
    if original!=materialized or not original:raise RuntimeError('Missing compiled config')
    for p in raw.glob('*.conf'):
        expected,report=canonicalize(p.read_text())
        if expected!=(compiled/p.name).read_text() or not report['command_multiset_preserved']:raise RuntimeError('Compiler provenance mismatch')


def prepare():
    if OUT.exists():raise RuntimeError('No overwrite')
    calibration=read(CAL/'summary.json');summary=read(SOURCE/'summary.json')
    if summary.get('first_error') or len(summary['endpoints'])!=2:raise RuntimeError('Compiled dev branches incomplete')
    entries=[];paths=[CAL/'plan.json',CAL/'summary.json',SOURCE/'plan.json',SOURCE/'summary.json']
    for item in calibration['records']:
        cid=item['case_id'];raw=Path(item['source']);compiled=Path(item['configs'])
        if item['unsupported']:raise RuntimeError('Do not apply unsupported compiler output')
        verify_transform(raw,compiled)
        kind=item['variant'] if item['variant'] in ('reference','fault') else 'saved_model_compiled'
        entries.append({'label':cid+'-'+item['variant'],'case_id':cid,'kind':kind,'configs':str(compiled),'target':item['target']})
        paths.extend([*raw.glob('*.conf'),*compiled.glob('*.conf'),compiled.parent/'transform.json',compiled.parent/'verification/result.json'])
    for endpoint in summary['endpoints']:
        cid=endpoint['case_id'];directory=Path(endpoint['directory']);raw=directory/'candidate';compiled=directory/'compiled'
        verify_transform(raw,compiled);record=read(directory/'record.json');response=read(directory/'raw-response.json');configs=json.loads(response['message']['content'])['configs']
        if any((raw/(name+'.conf')).read_text()!=text for name,text in configs.items()):raise RuntimeError('Raw output/config differs')
        entries.append({'label':cid+'-compiled-endpoint','case_id':cid,'kind':'new_model_compiled','configs':str(compiled),'repair_index':endpoint['repair_index']})
        paths.extend([directory/'record.json',directory/'raw-response.json',directory/'request.json',directory/'compiler.json',directory/'compiled-result.json',*raw.glob('*.conf'),*compiled.glob('*.conf')])
    entries.sort(key=lambda entry:entry['kind'] not in ('reference','fault'))
    # Freeze whole branch lineage (raw fail history is never replaced by compiled status).
    paths.extend(SOURCE.rglob('record.json'));paths.extend(SOURCE.rglob('request.json'));paths.extend(SOURCE.rglob('raw-response.json'))
    files=[*source_files(),*paths,Path(__file__).resolve(),ROOT/'ops/run_routing_remediation_lab.py',ROOT/'ops/run_dev_readiness.py']
    OUT.mkdir();save(OUT/'plan.json',{'scope':'10entries:4compiled controls,4saved model transforms,2chronological compiled repair endpoints. Raw/pipeline statuses separate; no generation or official score rewrite','compiler':VERSION,'entries':entries,'source_sha256':{str(p):sha(p) for p in files}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    if a.action=='prepare':prepare()
    plan=read(OUT/'plan.json')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Frozen compiler lab input changed: '+name)
    print('Verified10compiler entries with literal-command provenance; no generation.',flush=True)
    if a.action!='run':return
    v.lab.require_root()
    with acquire(ROOT):
        output=OUT/'replay';output.mkdir(exist_ok=False);rows=[];failure=None;restore=[]
        try:
            health_under_lock(output)
            for entry in plan['entries']:
                result=evaluate(entry['case_id'],'dev',Path(entry['configs']),output/entry['label']);assertion=None
                if entry['kind']=='reference':assertion=reference_assertion(result)
                elif entry['kind']=='fault':assertion=fault_assertion(result,entry['target'])['assertion_pass']
                row={**entry,'status':result['status'],'control_assertion':assertion,'disagreements':[d['property_id'] for d in result.get('disagreements',[])],'result':str(output/entry['label']/'result.json')};rows.append(row);save(output/'progress.json',rows);print(entry['label'],result['status'],'control',assertion,'disagreements',len(row['disagreements']),flush=True)
                if assertion is False:raise RuntimeError('Compiler independent control failed; stop')
                all_errors=result.get('checks',[])+result.get('errors',[])
                if any(e.get('property') in ('batfish_environment','evaluator_environment') and e.get('status')=='environment_error' for e in all_errors):raise RuntimeError('Infrastructure failed; stop')
        except Exception as exc:failure=f'{type(exc).__name__}: {exc}';print('BLOCKED',failure,flush=True)
        finally:
            for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                try:restore.append({'script':script,'exit_code':subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],cwd=ROOT,timeout=600).returncode})
                except Exception as exc:restore.append({'script':script,'error':str(exc)})
            save(output/'summary.json',{'scope':plan['scope'],'records':rows,'first_error':failure,'restore':restore,'model_calls':0,'note':'Compiled model configs differ from raw text; original raw verdicts preserved; workflow completion is not universal pass'})
        return int(bool(failure) or any(r.get('exit_code')!=0 for r in restore))


if __name__=='__main__':main()
