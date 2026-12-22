"""Independent BGP controls, saved-candidate counterfactuals, and both v10 model outputs."""
import argparse,json,shutil,subprocess,sys
from ipaddress import IPv4Interface,IPv4Network
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'ops'))
from dev_remediation_pilot import read,save,sha,fault_assertion
from benchmark_evaluator import evaluate,v
from benchmark_faults import mutate
from run_dev_readiness import source_files,reference_assertion
from a1_intent_routing.run_lock import acquire
SOURCE=ROOT/'runs/bgp-compact-v10-20261118'
OUT=ROOT/'runs/bgp-semantic-calibration-20261118'


def remove_nonconnected_networks(text,node):
    """Counterfactual only. Nonconnected origination is not universally invalid."""
    connected={IPv4Interface(i['ipv4']).network for i in node['interfaces']};kept=[];changes=[]
    for number,line in enumerate(text.splitlines(keepends=True),1):
        words=line.strip().split()
        if len(words)==2 and words[0]=='network':
            try:network=IPv4Network(words[1])
            except ValueError:network=None
            if network is not None and network not in connected:
                changes.append({'line':number,'statement':line.strip(),'scope':'counterfactual removal only; no validity or pass assertion'});continue
        kept.append(line)
    return ''.join(kept),changes


def prepare():
    summary=read(SOURCE/'summary.json')
    if summary.get('first_error') or len(summary['records'])!=2:raise RuntimeError('Need both completed v10 model calls')
    if OUT.exists():raise RuntimeError('Preserve existing calibration')
    OUT.mkdir();entries=[];inputs=[];changes={}
    manifest=read(ROOT/'data/benchmark/manifest.json')['entries']
    for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
        case=ROOT/next(e['path'] for e in manifest if e['case_id']==cid and e['split']=='dev')
        for kind in ('reference','fault'):
            d=OUT/'controls'/(cid+'-'+kind);d.parent.mkdir(exist_ok=True);target=None
            if kind=='reference':shutil.copytree(case/'reference',d)
            else:target=mutate(case,read(case/'public.json'),d)
            inputs.extend(d.glob('*.conf'));entries.append({'label':cid+'-'+kind,'case_id':cid,'kind':kind,'configs':str(d),'target':target})
    cid='dev_ebgp_prefix_01';saved=ROOT/'runs/dev-task-aware-controlled-20261118/dev_ebgp_prefix_01-A2-0/round-1'
    topology=read(ROOT/'topologies/sixrouter.json');nodes={n['name']:n for n in topology['nodes']}
    edited=OUT/'counterfactual-remove-nonconnected-network';edited.mkdir()
    for p in sorted((saved/'candidate').glob('*.conf')):
        text,removed=remove_nonconnected_networks(p.read_text(),nodes[p.stem]);(edited/p.name).write_text(text);changes[p.stem]=removed;inputs.extend([p,edited/p.name])
    if not any(changes.values()):raise RuntimeError('No proposed semantic contrast')
    entries.extend([{'label':'saved-disputed-original','case_id':cid,'kind':'diagnostic','configs':str(saved/'candidate')},
                    {'label':'saved-remove-nonconnected-network','case_id':cid,'kind':'counterfactual_not_model','configs':str(edited)}])
    extra=OUT/'counterfactual-reference-extra-origin';shutil.copytree(OUT/'controls/dev_ebgp_prefix_01-reference',extra)
    prefix=str(IPv4Interface(nodes['H2']['interfaces'][0]['ipv4']).network);p=extra/'R2.conf';old=p.read_text();marker=' address-family ipv4 unicast\n'
    if old.count(marker)!=1 or '  network '+prefix in old:raise RuntimeError('Unexpected public reference layout')
    p.write_text(old.replace(marker,marker+'  network '+prefix+'\n',1));inputs.extend(extra.glob('*.conf'))
    entries.append({'label':'reference-extra-transit-origin','case_id':cid,'kind':'counterfactual_not_model','configs':str(extra)})
    plan=read(SOURCE/'plan.json')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Generation source changed: '+name)
    for row in summary['records']:
        cid=row['case_id'];d=SOURCE/cid;record=read(d/'record.json');response=read(d/'raw-response.json')
        if not record['candidate_sha256']:
            if record['evaluation']['status']!='fail':raise RuntimeError('Unmaterialized candidate without output failure')
            entries.append({'label':cid+'-v10-model','case_id':cid,'kind':'model_output_failure','source_record':str(d/'record.json')})
            inputs.extend([d/'record.json',d/'request.json',d/'raw-response.json']);continue
        configs=json.loads(response['message']['content'])['configs']
        if any((d/'candidate'/(n+'.conf')).read_text()!=text for n,text in configs.items()):raise RuntimeError('Model candidate changed')
        entries.append({'label':cid+'-v10-model','case_id':cid,'kind':'model','configs':str(d/'candidate')});inputs.extend([d/'record.json',d/'request.json',d/'raw-response.json',*sorted((d/'candidate').glob('*.conf'))])
    inputs.extend([saved/'record.json',SOURCE/'summary.json',SOURCE/'plan.json'])
    files=[*source_files(),*inputs,Path(__file__).resolve(),ROOT/'ops/run_dev_readiness.py']
    save(OUT/'plan.json',{'scope':'9 predeclared entries:4controls,3semantic diagnostic configurations,2actual v10 model candidates; no new generation or favorable-side selection',
           'counterfactual_removals':changes,'entries':entries,'source_sha256':{str(p):sha(p) for p in files}})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    if a.action=='prepare':prepare()
    plan=read(OUT/'plan.json')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise RuntimeError('Frozen source changed: '+name)
    print('Verified9BGP entries; counterfactuals stay separate from model outputs; no generation.',flush=True)
    if a.action!='run':return
    v.lab.require_root()
    with acquire(ROOT):
        output=OUT/'replay';output.mkdir(exist_ok=False);rows=[];failure=None;restore=[]
        try:
            # --query does not try to reacquire the parent-held project lock.
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(output/'health')],check=True,cwd=ROOT,timeout=60)
            for entry in plan['entries']:
                if entry['kind']=='model_output_failure':
                    result=read(Path(entry['source_record']))['evaluation']
                    target=output/entry['label'];target.mkdir();save(target/'result.json',{'status':result['status'],'source_record':entry['source_record'],'lab_applied':False,'reason':'No complete model configuration; retain original output failure','reports':result.get('reports',[]),'errors':result.get('errors',[])})
                else:result=evaluate(entry['case_id'],'dev',Path(entry['configs']),output/entry['label'])
                assertion=None
                if entry['kind']=='reference':assertion=reference_assertion(result)
                if entry['kind']=='fault':assertion=fault_assertion(result,entry['target'])['assertion_pass']
                row={**entry,'status':result['status'],'disagreements':[d['property_id'] for d in result.get('disagreements',[])],'control_assertion':assertion,'result':str(output/entry['label']/'result.json')}
                rows.append(row);save(output/'progress.json',rows);print(entry['label'],result['status'],'disagreements',len(row['disagreements']),'control',assertion,flush=True)
                if assertion is False:raise RuntimeError('Independent control failed; stop')
                # Disagreements are the target of this calibration: retain them.
                # Transport/dependency failures still stop before next entry.
                errors=result.get('checks',[])+result.get('errors',[])
                if any(e.get('property') in ('batfish_environment','evaluator_environment') and e.get('status')=='environment_error' for e in errors):raise RuntimeError('Infrastructure failure; stop before next entry')
        except Exception as exc:failure=f'{type(exc).__name__}: {exc}';print('BLOCKED',failure,flush=True)
        finally:
            for script,action in [('six_lab.py','destroy'),('lab.py','reset')]:
                try:restore.append({'script':script,'exit_code':subprocess.run([sys.executable,str(ROOT/'scripts'/script),action],cwd=ROOT,timeout=600).returncode})
                except Exception as exc:restore.append({'script':script,'error':str(exc)})
            save(output/'summary.json',{'records':rows,'first_error':failure,'restore':restore,'model_calls':0,'scope':plan['scope'],'note':'Completion does not imply pass; counterfactual configurations never count as model successes'})
        return int(bool(failure) or any(r.get('exit_code')!=0 for r in restore))


if __name__=='__main__':raise SystemExit(main())
