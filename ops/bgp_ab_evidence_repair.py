"""One model-chosen atomic-v2 repair from retained parent using A/B facts."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as r
import continue_fresh_bgp_global as previous
import bgp_import_ab as ab_run
from a1_intent_routing import bgp_ab_evidence_feedback as feedback,bgp_object_transaction as atomic,bgp_patch_acceptance as admission
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-ab-evidence-repair-20261207-01'

def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for name,h in m['files'].items():
        if r.sha(Path(name))!=h:raise RuntimeError('Source/evidence drift:'+name)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing output')
    # Verify finished experiment evidence; none of its diagnostic configs enter payload.
    ab_run.check();ab=r.read(ROOT/'results/bgp-import-ab-20261207/completed.json')
    for path,h in ab['files_sha256'].items():
        if r.sha(Path(path))!=h:raise RuntimeError('A/B raw evidence drift')
    if ab['restore']['status']!='pass' or ab['deploys']!=2 or ab['model_calls']!=0:raise RuntimeError('A/B not ready')
    state=r.read(previous.OUT/'state.json');c=state['cases'][previous.CID]
    if state.get('inflight') or state['restore']['status']!='pass':raise RuntimeError('Parent run not safely terminal')
    parent,frame=r.assert_parent(c)
    payload=deepcopy(r.read(previous.OUT/'initial'/previous.CID/'payload.json'))
    payload['options']['num_predict']=4096;payload['format']=atomic.schema({n['id'] for n in parent['devices']})
    payload['messages'][0]['content']=(ROOT/'prompts/bgp-ab-atomic-v1.txt').read_text().strip()
    binding=admission.bind(parent,c['parent_id']);body=feedback.build(r.read(frame['result']),parent,frame,ab)
    payload['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'current_ir':parent},separators=(',',':'))},{'role':'user','content':json.dumps(body,separators=(',',':'))}]
    if 'DIAG_AB_IMPORT_ONLY' in json.dumps(payload):raise RuntimeError('Diagnostic map leaked into payload')
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context exceeds fixed budget:'+json.dumps(context))
    OUT.mkdir();r.save(OUT/'payload.json',payload);r.save(OUT/'context.json',context);r.save(OUT/'feedback.json',body)
    r.save(OUT/'binding.json',binding);r.save(OUT/'parent-ir.json',parent);r.save(OUT/'parent-frame.json',frame);r.save(OUT/'seen-before.json',c['seen'])
    old=r.read(previous.OUT/'manifest.json')
    files=[Path(__file__),ROOT/'src/a1_intent_routing/bgp_ab_evidence_feedback.py',ROOT/'tests/test_bgp_ab_evidence_feedback.py',ROOT/'prompts/bgp-ab-atomic-v1.txt',ROOT/'results/bgp-import-ab-20261207/completed.json',previous.OUT/'manifest.json',previous.OUT/'state.json',Path(c['parent_ir']),Path(c['parent_frame']),Path(frame['result']),*map(Path,frame['files']),*OUT.glob('*.json')]
    files += [ROOT/'src/a1_intent_routing/bgp_object_transaction.py',ROOT/'src/a1_intent_routing/bgp_patch_acceptance.py',ROOT/'src/a1_intent_routing/bgp_inline_compiler_v3.py']
    r.save(OUT/'manifest.json',{'version':feedback.VERSION,'scope':'one dev diagnostic repair after A/B; not original Control or primary score','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':c['parent_sha256'],'source_parent':c['parent_ir'],'source_frame':c['parent_frame'],'delta':'observed A/B root feedback,atomic-v2,patch4096; model/digest/other settings and grader unchanged','files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n')
    print('Prepared one A/B-evidence repair;no model call',json.dumps(context))

def run():
    m=check()
    with acquire(ROOT):
        if (OUT/'call-started.json').exists():raise RuntimeError('One call already started;no automatic retry')
        client=StreamingClient(stop_file=OUT/'STOP');version,_=client.request('/api/version');tags,_=client.request('/api/tags')
        if version['version']!='0.40.16' or not any(t['name']==m['model'] and t['digest'].removeprefix('sha256:')==m['model_digest'] for t in tags['models']):raise RuntimeError('Pinned service/model drift')
        payload=r.read(OUT/'payload.json');context=r.read(OUT/'context.json')
        r.save(OUT/'call-started.json',{'calls_started':1});summary={'status':'environment_error','network_checks':'not_run','calls_started':1,'full_pass':False,'parent_promoted':False}
        try:
            response,seconds=client.chat_once(payload,1800,OUT/'raw-response.json');metrics,missing=metric_snapshot(response)
            summary.update(metrics=metrics,metrics_unavailable=missing,http_seconds=seconds,done_reason=response.get('done_reason'))
            loaded,_=client.request('/api/ps');r.save(OUT/'loaded-model.json',loaded)
            if response.get('prompt_eval_count')!=context['prompt_tokens'] or not any(t.get('digest','').removeprefix('sha256:')==m['model_digest'] and t.get('context_length')==m['options']['num_ctx'] for t in loaded.get('models',[])):raise RuntimeError('Tokenizer/model/context drift')
            if response.get('done_reason')!='stop':raise ValueError('Incomplete atomic output')
            patch=r.unique_json(response['message']['content']);r.save(OUT/'patch.json',patch)
            parent=r.read(OUT/'parent-ir.json');candidate,early=admission.propose(parent,patch,r.read(OUT/'binding.json'),r.read(OUT/'seen-before.json'))
            r.save(OUT/'candidate-ir.json',candidate)
            if early:summary.update(status='fail',gate='atomic_admission',decision=early)
            else:
                configs=atomic.render(candidate,r.public_data(previous.CID)[3]);(OUT/'configs').mkdir()
                for n,text in configs.items():(OUT/'configs'/(n+'.conf')).write_text(text)
                summary.update(status='pass',gate='codec_render_only',action_count=len(patch['actions']),candidate_sha256=admission.ir_hash(candidate))
        except (ValueError,KeyError,TypeError) as exc:summary.update(status='fail',error=str(exc))
        except Exception as exc:summary.update(error=str(exc))
        finally:r.save(OUT/'summary.json',summary)
        print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('A/B repair hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
