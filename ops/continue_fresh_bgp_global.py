"""Bounded BGP02 continuation from frozen fresh-v2 parent; no regeneration."""
import sys,json
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as runner
import fresh_bgp_dev_v2 as source
from a1_intent_routing import fresh_bgp_global_parent as transport
OUT=ROOT/'runs/fresh-bgp-global-continuation-20261207-02'
CID='dev_ebgp_prefix_02'
_original_summary=runner.summarize

def summarize(state):
    c=state['cases'].get(CID,{})
    if c.get('terminal')=='context_blocked_before_call':
        text=c.get('context_error','')
        if not text.startswith('Measured Control request exceeds context'):
            c['terminal']='request_build_blocked_before_call'
            c['request_build_error']=c.pop('context_error','')
    runner.save(OUT/'state.json',state)
    result=_original_summary(state)
    result.update(scope='BGP02 continuation diagnostic;2 historical calls plus at most4 new calls',
        inherited_calls=2,new_calls_started=max(0,state['calls_started']-2),new_call_ceiling=4,
        method_delta=transport.VERSION)
    runner.save(OUT/'summary.json',result)
    return result

def configure():
    runner.OUT=OUT;runner.CASES=[CID]
    runner.flow.VERSION='fresh-bgp-global-parent-continuation-v1'
    runner.flow.patch_request=transport.patch_request
    runner.summarize=summarize

def prepare():
    if OUT.exists():raise RuntimeError('Preserve existing continuation')
    old_out=runner.OUT;runner.OUT=source.OUT
    try:m=runner.check()
    finally:runner.OUT=old_out
    state=runner.read(source.OUT/'state.json');c=deepcopy(state['cases'][CID])
    if state.get('inflight') or state['restore']['status']!='pass':raise RuntimeError('Source not safely terminal')
    if len(c['records'])!=2 or c.get('context_error')!='Cannot invent an unattached policy':raise RuntimeError('Unexpected source history')
    parent,frame=runner.assert_parent(c)
    initial=runner.read(source.OUT/'initial'/CID/'payload.json')
    prompt=(source.OUT/'atomic-control-prompt.txt').read_text()
    payload,binding,ctx=transport.patch_request(initial,parent,frame,c['parent_id'],prompt.strip(),runner.CorrectedGuard())
    OUT.mkdir();runner.save(OUT/'initial'/CID/'payload.json',initial)
    (OUT/'atomic-control-prompt.txt').write_text(prompt)
    runner.save(OUT/'preflight/payload.json',payload);runner.save(OUT/'preflight/context.json',ctx);runner.save(OUT/'preflight/binding.json',binding)
    c['source_terminal']=c.pop('terminal');c['source_context_error']=c.pop('context_error');c.pop('final_verdict',None)
    c['terminal']=None
    files=deepcopy(m['files'])
    paths=[Path(__file__),ROOT/'ops/run_fresh_bgp_global_continuation.sh',ROOT/'src/a1_intent_routing/fresh_bgp_global_parent.py',ROOT/'tests/test_fresh_bgp_global_parent.py',source.OUT/'manifest.json',source.OUT/'manifest.sha256',source.OUT/'state.json',*map(Path,frame['files']),Path(c['parent_ir']),Path(c['parent_frame']),*OUT.rglob('*.json'),OUT/'atomic-control-prompt.txt']
    files.update({str(p.relative_to(ROOT)):runner.sha(p) for p in paths if p.is_file()})
    m.update(version=runner.flow.VERSION,cases=[CID],files=files,scope='continuation from fresh-v2 BGP02 only;not a new initial trial',
        source_run=str(source.OUT),inherited_calls=2,max_new_calls=4,total_trajectory_ceiling=6,
        parent_transport='exact global IR with policy IDs and none preserved; atomic codec unchanged',
        source_parent_sha256=c['parent_sha256'])
    runner.save(OUT/'manifest.json',m);(OUT/'manifest.sha256').write_text(runner.sha(OUT/'manifest.json')+'\n')
    runner.save(OUT/'state.json',{'calls_started':2,'cases':{CID:c},'restore':{'status':'not_run'}})
    print('Verified source parent and Control feedback; context4880+1536+64; max4 new calls;zero generation')

if __name__=='__main__':
    configure()
    if len(sys.argv)>1 and sys.argv[1]=='prepare':prepare()
    else:runner.main()
