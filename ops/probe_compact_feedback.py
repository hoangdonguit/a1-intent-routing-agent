"""Two saved-parent dev diagnostics, one call each; not campaign continuation."""
import argparse
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import run_dev_hybrid as common
from a1_intent_routing.compact_feedback import payload, VERSION
from a1_intent_routing.bgp_plan import unique_json, semantic_digest
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.verifiers import syntax_checker, Evidence
from a1_intent_routing.policy import check_protocols
from a1_intent_routing.batfish import verify
from a1_intent_routing.contracts import CaseOracle
from a1_intent_routing.ollama_client import OllamaClient, metric_snapshot
from a1_intent_routing.run_lock import acquire
from jsonschema.exceptions import ValidationError

OUT=ROOT/'runs/compact-feedback-dev-20261124-01'
CASES=['dev_ebgp_prefix_01','dev_ebgp_prefix_02']


def checked():
    plan=common.read(OUT/'manifest.json')
    if common.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():
        raise RuntimeError('Diagnostic manifest drift')
    for name,h in plan['files'].items():
        if common.sha(ROOT/name)!=h:raise RuntimeError('Diagnostic source drift: '+name)
    common.checked(True)
    return plan


def prepare():
    common.checked(True)
    if OUT.exists():raise RuntimeError('Preserve prior diagnostic')
    state=common.read(common.OUT/'state.json');requests={};contexts={};parents={}
    for cid in CASES:
        rec=state['trajectories'][cid+'--A2--0']['records'][0]
        source=Path(rec['directory']);_,topology,_,_=load_case(ROOT,cid)
        parent=common.read(source/'ir.json');result=common.read(source/'result.json')
        initial=common.read(common.OUT/'initial'/(cid+'.json'))
        request=payload(initial,'A2',parent,result,topology)
        measured=common.CorrectedGuard().measure(request)
        if not measured['within_budget']:raise RuntimeError('Compact payload still exceeds budget')
        requests[cid]=request;contexts[cid]=measured;parents[cid]=str(source.relative_to(ROOT))
    OUT.mkdir()
    for cid,request in requests.items():
        (OUT/cid).mkdir();common.save(OUT/cid/'payload.json',request)
    files=common.source_hashes()
    files.update({str(p.relative_to(ROOT)):common.sha(p) for p in
        [Path(__file__),ROOT/'src/a1_intent_routing/compact_feedback.py',ROOT/'tests/test_compact_feedback.py']})
    for cid,source in parents.items():
        for p in [ROOT/source/'ir.json',ROOT/source/'result.json',OUT/cid/'payload.json']:
            files[str(p.relative_to(ROOT))]=common.sha(p)
    common.save(OUT/'manifest.json',dict(version=VERSION,scope='two saved-parent A2 diagnostics, one call per case, not standard trajectories or frozen72 score',
        max_calls=2,parents=parents,contexts=contexts,files=files,primary_updated=False))
    (OUT/'manifest.sha256').write_text(common.sha(OUT/'manifest.json')+'\n')
    print('Prepared2 diagnostics, zero generation.',contexts,flush=True)


def run(cid):
    manifest=checked();target=OUT/cid
    client=OllamaClient();common.verify_model(client)
    request=common.read(target/'payload.json');measured=common.CorrectedGuard().measure(request)
    if not measured['within_budget']:raise RuntimeError('Context overflow before call')
    with acquire(ROOT):
        if (target/'call-started.json').exists():raise RuntimeError('No retry of saved attempt')
        common.save(target/'call-started.json',{'at':time.time(),'max_calls':1})
        row={'case_id':cid,'version':VERSION,'status':'environment_error','full_verified_pass':False,'lab_status':'not_run'}
        try:
            response,seconds=client.chat_once(request,900,target/'raw-response.json')
            metrics,missing=metric_snapshot(response);row.update(metrics=metrics,missing_metrics=missing,http_seconds=seconds)
            loaded,_=client.request('/api/ps');common.save(target/'loaded-model.json',loaded)
            if not any(m.get('digest','').removeprefix('sha256:')==common.contract.MODEL_DIGEST and
                       m.get('context_length')==request['options']['num_ctx'] for m in loaded.get('models',[])):
                raise RuntimeError('Loaded model/context mismatch')
            if response.get('prompt_eval_count')!=measured['prompt_tokens']:raise RuntimeError('Token counter mismatch')
            if not response.get('done') or response.get('done_reason')!='stop':raise ValueError('Incomplete output')
            parent=common.read(ROOT/manifest['parents'][cid]/'ir.json')
            public,topology,base,directory=load_case(ROOT,cid)
            wire=unique_json(response['message']['content']);common.save(target/'wire.json',wire)
            from jsonschema import Draft202012Validator
            Draft202012Validator(common.contract.schema(base,True)).validate(wire)
            row['raw_ir_schema_valid']=True
            candidate,configs=common.contract.materialize(wire,base,base,parent,True)
            common.save(target/'ir.json',candidate)
            row.update(candidate_hash=semantic_digest(candidate),network_decisions_changed=semantic_digest(candidate)!=semantic_digest(parent))
            (target/'configs').mkdir()
            for node,text in configs.items():(target/'configs'/(node+'.conf')).write_text(text)
            paths={n:target/'configs'/(n+'.conf') for n in base}
            syntax=syntax_checker(paths,topology,common.read(ROOT/'labs/sixrouter/images.lock.json'),Evidence(target/'syntax')).to_dict()
            common.save(target/'syntax.json',syntax);row['syntax_status']=syntax['status']
            if syntax['status']!='pass':row['status']=syntax['status'];return
            scope=check_protocols(topology,paths,['bgp'],fixed_asns=public['specification']['bgp']['asns'])
            common.save(target/'scope.json',scope);row['scope_status']=scope['status']
            if scope['status']!='pass':row['status']=scope['status'];return
            raw=common.read(directory/'oracle.json');oracle=CaseOracle.from_dict({k:v for k,v in raw.items() if k!='prefix_checks'},topology)
            bf=verify(topology,oracle,paths,target/'batfish',public_spec=public['specification'],prefix_checks=raw.get('prefix_checks',[]))
            common.save(target/'batfish.json',bf);row.update(batfish_status=bf['status'],status='fail' if bf['status']=='fail' else 'environment_error',gate='offline_only_lab_not_run')
        except (ValueError,KeyError,TypeError,ValidationError) as exc:
            row.update(status='fail',error=str(exc),gate='output_or_materialization')
        except Exception as exc:
            row.update(error=f'{type(exc).__name__}: {exc}',gate='environment')
            raise
        finally:
            common.save(target/'summary.json',row);print(row,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('action',choices=['prepare','check','run'])
    parser.add_argument('--case',choices=CASES)
    args=parser.parse_args()
    if args.action=='prepare':prepare()
    elif args.action=='check':checked();print('Diagnostic hashes verified; zero generation.')
    elif not args.case:parser.error('--case required, one call only')
    else:run(args.case)
