"""One complete decision-table diagnostic, lowered to unchanged atomic-v2."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_obligation_study as prior
from a1_intent_routing import bgp_decision_table as table,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
r=prior.r
OUT=ROOT/'runs/bgp-decision-table-study-20261207-01'
def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest changed')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Source changed:'+p)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve run')
    old=prior.check();parent=r.read(prior.OUT/'parent-ir.json');frame=r.read(prior.OUT/'parent-frame.json')
    if not admission.verify_snapshot(frame) or admission.ir_hash(parent)!=old['parent_sha256']:raise RuntimeError('Parent provenance invalid')
    payload=deepcopy(r.read(prior.OUT/'payload.json'));payload['format']=table.schema(parent);payload['messages'][0]['content']=(ROOT/'prompts/bgp-decision-table-v1.txt').read_text().strip()
    body=json.loads(payload['messages'][-1]['content']);body['last_rejected_patch_replay']={'reason':'no_op','remaining_IN':14,'remaining_OUT':14,'remaining_origin_coverage':15,'actions':'13 export edits repeated the existing permit decisions; no parent change'}
    body['output_contract']='Return all required table keys, not atomic actions. Each policy reference and every prefix list is your choice. Neutral p1/p2 definitions are lowered literally for each explicitly chosen binding. Parent peer metadata is fixed only for this diagnostic repair scope.'
    payload['messages'][-1]['content']=json.dumps(body,separators=(',',':'))
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context exceeds fixed budget')
    OUT.mkdir()
    for name in ('parent-ir.json','parent-frame.json','parent-ledger.json','binding.json','seen-before.json'):
        r.save(OUT/name,r.read(prior.OUT/name))
    r.save(OUT/'payload.json',payload);r.save(OUT/'context.json',context);r.save(OUT/'feedback.json',body)
    files=[Path(__file__),ROOT/'src/a1_intent_routing/bgp_decision_table.py',ROOT/'tests/test_bgp_decision_table.py',ROOT/'prompts/bgp-decision-table-v1.txt',prior.OUT/'manifest.json',prior.OUT/'summary.json',prior.OUT/'candidate-ledger.json',ROOT/'ops/bgp_obligation_study.py',ROOT/'src/a1_intent_routing/bgp_obligations.py',ROOT/'src/a1_intent_routing/bgp_offline_policy_probes.py',*map(Path,frame['files']),*OUT.glob('*.json')]
    files += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'src/a1_intent_routing/bgp_object_transaction.py',ROOT/'src/a1_intent_routing/bgp_inline_compiler_v3.py']
    r.save(OUT/'manifest.json',{'version':table.VERSION,'scope':'one diagnostic table proposal;not primary/A2 protocol replacement','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':old['parent_sha256'],'codec':atomic.VERSION,'acceptor':admission.VERSION,'delta':'complete required decision keys and two model-chosen reusable policy slots;fixed verified parent peer metadata;no answer defaults','files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n')
    print('One table proposal prepared;zero generation',json.dumps(context))

def run():
    m=check()
    with acquire(ROOT):
        if (OUT/'call-started.json').exists():raise RuntimeError('One call already started;no retry')
        client=StreamingClient(stop_file=OUT/'STOP');version,_=client.request('/api/version');tags,_=client.request('/api/tags')
        if version['version']!='0.40.16' or not any(t['name']==m['model'] and t['digest'].removeprefix('sha256:')==m['model_digest'] for t in tags['models']):raise RuntimeError('Pinned service/model mismatch')
        r.save(OUT/'call-started.json',{'calls_started':1});summary={'status':'environment_error','calls_started':1,'network_checks':'not_run','full_pass':False,'parent_promoted':False}
        try:
            response,seconds=client.chat_once(r.read(OUT/'payload.json'),1800,OUT/'raw-response.json');metrics,missing=metric_snapshot(response)
            summary.update(metrics=metrics,metrics_unavailable=missing,http_seconds=seconds,done_reason=response.get('done_reason'))
            loaded,_=client.request('/api/ps');r.save(OUT/'loaded-model.json',loaded)
            if response.get('prompt_eval_count')!=r.read(OUT/'context.json')['prompt_tokens'] or not any(t.get('digest','').removeprefix('sha256:')==m['model_digest'] and t.get('context_length')==m['options']['num_ctx'] for t in loaded.get('models',[])):raise RuntimeError('Tokenizer/model/context mismatch')
            if response.get('done_reason')!='stop':raise ValueError('Incomplete decision table')
            decision=r.unique_json(response['message']['content']);r.save(OUT/'decision-table.json',decision)
            parent=r.read(OUT/'parent-ir.json');patch=table.lower(parent,decision);r.save(OUT/'patch.json',patch)
            candidate,early=admission.propose(parent,patch,r.read(OUT/'binding.json'),r.read(OUT/'seen-before.json'));r.save(OUT/'candidate-ir.json',candidate)
            if early:summary.update(status='fail',gate='atomic_admission',decision=early)
            else:
                configs=atomic.render(candidate,r.public_data('dev_ebgp_prefix_02')[3]);(OUT/'configs').mkdir()
                for n,text in configs.items():(OUT/'configs'/(n+'.conf')).write_text(text)
                summary.update(status='pass',gate='codec_render_only',action_count=len(patch['actions']),candidate_sha256=admission.ir_hash(candidate))
        except (ValueError,KeyError,TypeError) as exc:summary.update(status='fail',error=str(exc))
        except Exception as exc:summary['error']=str(exc)
        finally:r.save(OUT/'summary.json',summary)
        print(json.dumps(summary,indent=2),flush=True)
    saved=prior.OUT;prior.OUT=OUT
    try:prior.evaluate_offline()
    finally:prior.OUT=saved

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Decision table hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
