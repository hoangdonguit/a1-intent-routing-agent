"""One public BGP02 initial-output diagnostic; no lab and no retries."""
import json,sys,time
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as old
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.fresh_bgp_flow import parse_initial
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
from finish_bgp_7b_pair import CorrectedGuard
OUT=ROOT/'runs/fresh-bgp-output4096-probe-20261206-01'

def main():
    with acquire(ROOT):
        manifest=old.check()
        if OUT.exists():raise RuntimeError('Preserve diagnostic; no retries')
        payload=deepcopy(old.read(old.OUT/'initial/dev_ebgp_prefix_02/payload.json'))
        payload['options']['num_predict']=4096
        context=CorrectedGuard().measure(payload)
        if not context['within_budget']:raise RuntimeError('Context capacity insufficient')
        client=StreamingClient(stop_file=OUT/'STOP')
        tags,_=client.request('/api/tags');version,_=client.request('/api/version')
        if version['version']!='0.40.16' or not any(m['name']==manifest['model'] and m['digest'].removeprefix('sha256:')==manifest['model_digest'] for m in tags['models']):raise RuntimeError('Pinned model/service mismatch')
        OUT.mkdir();old.save(OUT/'payload.json',payload);old.save(OUT/'context.json',context)
        old.save(OUT/'manifest.json',{'version':'fresh-initial-budget4096-probe-v1','calls_limit':1,'source_manifest_sha256':old.sha(old.OUT/'manifest.json'),'model_digest':manifest['model_digest'],'delta':{'initial_num_predict':[1536,4096]},'feedback_and_patch_settings':'unchanged;not exercised','payload_sha256':old.sha(OUT/'payload.json'),'network_checks':'not_run'})
        result={'status':'environment_error','network_checks':'not_run','calls_started':1}
        try:
            response,seconds=client.chat_once(payload,1800,OUT/'raw-response.json')
            metrics,missing=metric_snapshot(response)
            result.update(done_reason=response.get('done_reason'),metrics=metrics,metrics_unavailable=missing,http_seconds=seconds)
            if response.get('prompt_eval_count')!=context['prompt_tokens']:raise RuntimeError('Tokenizer mismatch')
            try:
                ir=parse_initial(response,old.public_data('dev_ebgp_prefix_02')[3]);old.save(OUT/'ir.json',ir)
                configs=old.atomic.render(ir,old.public_data('dev_ebgp_prefix_02')[3]);(OUT/'configs').mkdir()
                for name,text in configs.items():(OUT/'configs'/(name+'.conf')).write_text(text)
                result.update(status='pass',scope='IR semantic validity and render only; not FRR/network pass')
            except old.PlanError as exc:result.update(status='fail',error=str(exc),path=exc.path)
        except Exception as exc:result.update(error=str(exc))
        finally:
            result['restore']={'status':'not_required','reason':'no lab/host networking modified'}
            old.save(OUT/'summary.json',result)
        print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
