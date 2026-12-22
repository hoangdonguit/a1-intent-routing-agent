"""One output repair using actual completed 4096 diagnostic response/errors."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as old
import fresh_bgp_output_probe as source
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.fresh_bgp_flow import output_repair_request,parse_initial
from a1_intent_routing.ollama_client import metric_snapshot
from finish_bgp_7b_pair import CorrectedGuard
OUT=ROOT/'runs/fresh-bgp-output4096-repair-probe-20261206-01'
def main():
 with acquire(ROOT):
  if OUT.exists():raise RuntimeError('Preserve output;no retry')
  old.check();before=old.read(source.OUT/'summary.json')
  if before['status']!='fail' or before['done_reason']!='stop':raise RuntimeError('Expected complete invalid source output')
  initial=old.read(source.OUT/'payload.json');raw=old.read(source.OUT/'raw-response.json')['message']['content']
  report=old.failure('fail','output_contract','output_validator',before['error'],before['path'])
  payload,context=output_repair_request(initial,raw,report,CorrectedGuard())
  client=StreamingClient(stop_file=OUT/'STOP');tags,_=client.request('/api/tags')
  m=old.read(source.OUT/'manifest.json')
  if not any(x['name']==payload['model'] and x['digest'].removeprefix('sha256:')==m['model_digest'] for x in tags['models']):raise RuntimeError('Model drift')
  OUT.mkdir();old.save(OUT/'payload.json',payload);old.save(OUT/'context.json',context);old.save(OUT/'feedback.json',report)
  old.save(OUT/'manifest.json',{'version':'fresh-output-repair-probe-v1','calls_limit':1,'source_raw_sha256':old.sha(source.OUT/'raw-response.json'),'payload_sha256':old.sha(OUT/'payload.json'),'model_digest':m['model_digest'],'options':payload['options'],'network_checks':'not_run'})
  result={'status':'environment_error','calls_started':1,'network_checks':'not_run'}
  try:
   response,seconds=client.chat_once(payload,1800,OUT/'raw-response.json');metrics,missing=metric_snapshot(response)
   result.update(done_reason=response.get('done_reason'),metrics=metrics,metrics_unavailable=missing,http_seconds=seconds)
   if response.get('prompt_eval_count')!=context['prompt_tokens']:raise RuntimeError('Tokenizer mismatch')
   try:
    ir=parse_initial(response,old.public_data('dev_ebgp_prefix_02')[3]);old.save(OUT/'ir.json',ir)
    configs=old.atomic.render(ir,old.public_data('dev_ebgp_prefix_02')[3]);(OUT/'configs').mkdir()
    for n,t in configs.items():(OUT/'configs'/(n+'.conf')).write_text(t)
    result.update(status='pass',scope='IR validation/render only;not network pass')
   except old.PlanError as exc:result.update(status='fail',error=str(exc),path=exc.path)
  except Exception as exc:result.update(error=str(exc))
  finally:
   result['restore']={'status':'not_required','reason':'no lab touched'};old.save(OUT/'summary.json',result)
  print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
