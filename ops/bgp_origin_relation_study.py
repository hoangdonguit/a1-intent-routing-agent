"""Continue latest model draft by source relation; original parent retained."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_prefix_predicate_study as source
import bgp_decision_table_study as table_run
import bgp_obligation_study as gates
from a1_intent_routing import bgp_prefix_sources as relation,bgp_decision_table as table,bgp_patch_acceptance as admission,bgp_object_transaction as atomic
from a1_intent_routing.ollama_stream import StreamingClient
from a1_intent_routing.ollama_client import metric_snapshot
from a1_intent_routing.run_lock import acquire
r=source.r
OUT=ROOT/'runs/bgp-origin-relation-study-20261207-01'
def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Source drift:'+p)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve run')
    old=source.check();ledger=r.read(source.OUT/'candidate-ledger.json')
    if any(row['state']=='open' and row['family']=='OUT' for row in ledger['rows']):raise RuntimeError('OUT choices not ready for preservation')
    parent=r.read(source.OUT/'parent-ir.json');frame=r.read(source.OUT/'parent-frame.json')
    if not admission.verify_snapshot(frame) or admission.ir_hash(parent)!=old['parent_sha256']:raise RuntimeError('Actual parent invalid')
    draft=r.read(source.OUT/'decision-table.json');view=r.read(source.OUT/'public-prefix-requirements.json');prefixes=[p['prefix'] for p in view['prefix_requirements']];routers=[n['id'] for n in parent['devices']]
    payload=deepcopy(r.read(source.OUT/'payload.json'));payload['format']=relation.schema(prefixes,routers)
    payload['messages'][0]['content']='Return only sources_by_prefix JSON. For each prefix choose the complete list of routers that will originate it. Every source is your choice; an empty list means nowhere. This replaces all prior originate lists, not appends. Preserve public source availability and calibrated coverage using the supplied public attachment/interface facts. A LAN being learned remotely via BGP does not itself require a local network declaration on every learning router. Current model-chosen policies/bindings stay fixed in the draft; the actual controller parent is unchanged. Do not output FRR or policy edits.'
    payload['messages'][-1]['content']=json.dumps({'scope':'origin-only follow-up to your latest rejected draft,not a promoted parent','public_prefix_requirements':view,'open_origin_coverage':[{'router':v['device'],'prefix':v['prefix']} for v in ledger['rows'] if v['family']=='ORIGINATION'],'missing_source':[v for v in ledger['rows'] if v['id'].startswith('KEEP_SOURCE:') and v['state']=='open'],'choose_complete_sources_for_each_prefix':prefixes},separators=(',',':'))
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context overflow')
    OUT.mkdir()
    for name in ('parent-ir.json','parent-frame.json','parent-ledger.json','binding.json'):
        r.save(OUT/name,r.read(source.OUT/name))
    seen=r.read(source.OUT/'seen-before.json')+[admission.ir_hash(r.read(source.OUT/'candidate-ir.json'))];r.save(OUT/'seen-before.json',list(dict.fromkeys(seen)))
    r.save(OUT/'payload.json',payload);r.save(OUT/'context.json',context);r.save(OUT/'draft-table.json',draft)
    files=[Path(__file__),ROOT/'src/a1_intent_routing/bgp_prefix_sources.py',ROOT/'tests/test_bgp_prefix_sources.py',ROOT/'src/a1_intent_routing/bgp_decision_table.py',ROOT/'ops/bgp_obligation_study.py',source.OUT/'manifest.json',source.OUT/'decision-table.json',source.OUT/'candidate-ledger.json',source.OUT/'public-prefix-requirements.json',*map(Path,frame['files']),*OUT.glob('*.json')]
    files += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'src/a1_intent_routing/bgp_object_transaction.py',ROOT/'src/a1_intent_routing/bgp_obligations.py',ROOT/'src/a1_intent_routing/bgp_offline_policy_probes.py']
    r.save(OUT/'manifest.json',{'version':relation.VERSION,'scope':'staged diagnostic follow-up,policies from latest own draft;not standardA2 or new accepted parent','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':old['parent_sha256'],'draft_source':str(source.OUT),'prefixes':prefixes,'routers':routers,'files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n');print('Origin relation prepared',json.dumps(context))

def run():
    m=check()
    with acquire(ROOT):
        if (OUT/'call-started.json').exists():raise RuntimeError('One call already started;no retry')
        client=StreamingClient(stop_file=OUT/'STOP');tags,_=client.request('/api/tags')
        if not any(t['name']==m['model'] and t['digest'].removeprefix('sha256:')==m['model_digest'] for t in tags['models']):raise RuntimeError('Pinned model mismatch')
        r.save(OUT/'call-started.json',{'calls_started':1});summary={'status':'environment_error','calls_started':1,'network_checks':'not_run','full_pass':False,'parent_promoted':False}
        try:
            response,seconds=client.chat_once(r.read(OUT/'payload.json'),1800,OUT/'raw-response.json');metrics,missing=metric_snapshot(response);summary.update(metrics=metrics,metrics_unavailable=missing,http_seconds=seconds,done_reason=response.get('done_reason'))
            loaded,_=client.request('/api/ps');r.save(OUT/'loaded-model.json',loaded)
            if response.get('prompt_eval_count')!=r.read(OUT/'context.json')['prompt_tokens'] or not any(t.get('digest','').removeprefix('sha256:')==m['model_digest'] and t.get('context_length')==m['options']['num_ctx'] for t in loaded.get('models',[])):raise RuntimeError('Model/context/tokenizer mismatch')
            if response.get('done_reason')!='stop':raise ValueError('Incomplete source relation')
            choices=r.unique_json(response['message']['content']);r.save(OUT/'source-relation.json',choices)
            full=relation.lower(choices,r.read(OUT/'draft-table.json'),m['prefixes'],m['routers']);r.save(OUT/'decision-table.json',full)
            parent=r.read(OUT/'parent-ir.json');patch=table.lower(parent,full);r.save(OUT/'patch.json',patch)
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
    old=gates.OUT;gates.OUT=OUT
    try:gates.evaluate_offline()
    finally:gates.OUT=old
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Source relation hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
