"""One bounded diagnostic patch from the retained fresh BGP02 parent."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as r
import continue_fresh_bgp_global as prev
from a1_intent_routing import bgp_root_feedback as feedback,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-root-feedback-probe-20261207-01'
def main():
 with acquire(ROOT):
  if OUT.exists():raise RuntimeError('Preserve diagnostic;no retry')
  state=r.read(prev.OUT/'state.json');c=state['cases'][prev.CID];ir,frame=r.assert_parent(c)
  if state['restore']['status']!='pass' or state.get('inflight'):raise RuntimeError('Source not terminal')
  initial=r.read(prev.OUT/'initial'/prev.CID/'payload.json');payload=deepcopy(initial)
  payload['options']['num_predict']=4096;payload['format']=atomic.schema({d['id'] for d in ir['devices']})
  payload['messages'][0]['content']=(prev.OUT/'atomic-control-prompt.txt').read_text().strip()
  body=feedback.build(r.read(frame['result']),ir)
  body['last_rejected_attempt']={'patch':r.read(Path(c['records'][-1]['directory'])/'patch.json'),
    'reason':'insufficient_evidence','observed_export_pass':28,'observed_export_fail':1,'observed_lab_fail':13,'parent_was_not_promoted':True}
  binding=admission.bind(ir,c['parent_id'])
  payload['messages'] += [{'role':'assistant','content':json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'current_ir':ir},separators=(',',':'))},{'role':'user','content':json.dumps(body,separators=(',',':'))}]
  context=r.CorrectedGuard().measure(payload)
  if not context['within_budget']:raise RuntimeError('Measured context insufficient')
  client=StreamingClient(stop_file=OUT/'STOP');tags,_=client.request('/api/tags');manifest=r.read(prev.OUT/'manifest.json')
  if not any(t['name']==payload['model'] and t['digest'].removeprefix('sha256:')==manifest['model_digest'] for t in tags['models']):raise RuntimeError('Model drift')
  OUT.mkdir();r.save(OUT/'payload.json',payload);r.save(OUT/'feedback.json',body);r.save(OUT/'context.json',context);r.save(OUT/'parent-ir.json',ir);r.save(OUT/'binding.json',binding)
  r.save(OUT/'manifest.json',{'version':feedback.VERSION,'scope':'one dev diagnostic,not Control protocol or primary replacement','call_ceiling':1,'delta':'all observed failure families,full rejected patch,output4096 instead1536','model_digest':manifest['model_digest'],'source_parent':c['parent_ir'],'source_frame':c['parent_frame'],'source_parent_sha256':c['parent_sha256'],'sources':{str(p):r.sha(p) for p in [Path(__file__),ROOT/'src/a1_intent_routing/bgp_root_feedback.py',Path(c['parent_ir']),Path(c['parent_frame']),Path(frame['result']),OUT/'payload.json']}})
  result={'status':'environment_error','network_checks':'not_run','calls_started':1}
  try:
   response,seconds=client.chat_once(payload,1800,OUT/'raw-response.json');metrics,missing=metric_snapshot(response);result.update(metrics=metrics,metrics_unavailable=missing,http_seconds=seconds,done_reason=response.get('done_reason'))
   if response.get('prompt_eval_count')!=context['prompt_tokens']:raise RuntimeError('Tokenizer mismatch')
   if response.get('done_reason')!='stop':raise ValueError('Incomplete patch')
   patch=r.unique_json(response['message']['content']);r.save(OUT/'patch.json',patch)
   candidate,early=admission.propose(ir,patch,binding,c['seen'])
   r.save(OUT/'candidate-ir.json',candidate)
   if early:result.update(status='fail',gate='atomic_admission',decision=early)
   else:
    configs=atomic.render(candidate,r.public_data(prev.CID)[3]);(OUT/'configs').mkdir()
    for n,t in configs.items():(OUT/'configs'/(n+'.conf')).write_text(t)
    result.update(status='pass',gate='codec_render_only',action_count=len(patch['actions']),candidate_sha256=admission.ir_hash(candidate),full_pass=False)
  except (ValueError,KeyError,TypeError) as exc:result.update(status='fail',error=str(exc))
  except Exception as exc:result.update(error=str(exc))
  finally:r.save(OUT/'summary.json',result)
  print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
