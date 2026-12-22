"""One structured-public-predicate diagnostic using the same decision table."""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_table_public_facts_study as base
import bgp_decision_table_study as generation
from a1_intent_routing.bgp_public_prefix_requirements import build,VERSION
r=base.r
OUT=ROOT/'runs/bgp-prefix-predicate-study-20261207-01'
def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Source drift:'+p)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve run')
    old=base.check();payload=deepcopy(r.read(base.OUT/'payload.json'))
    public,_,topology,_=r.public_data('dev_ebgp_prefix_02');view=build(public,topology)
    body=json.loads(payload['messages'][-1]['content']);body['typed_public_prefix_requirements']=view
    payload['messages'][-1]['content']=json.dumps(body,separators=(',',':'))
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context too large')
    OUT.mkdir()
    for name in ('parent-ir.json','parent-frame.json','parent-ledger.json','binding.json'):
        r.save(OUT/name,r.read(base.OUT/name))
    seen=r.read(base.OUT/'seen-before.json')+[r.admission.ir_hash(r.read(base.OUT/'candidate-ir.json'))];r.save(OUT/'seen-before.json',list(dict.fromkeys(seen)))
    r.save(OUT/'payload.json',payload);r.save(OUT/'context.json',context);r.save(OUT/'feedback.json',body);r.save(OUT/'public-prefix-requirements.json',view)
    files=[Path(__file__),ROOT/'src/a1_intent_routing/bgp_public_prefix_requirements.py',ROOT/'tests/test_bgp_public_prefix_requirements.py',ROOT/'ops/bgp_decision_table_study.py',ROOT/'ops/bgp_obligation_study.py',base.OUT/'manifest.json',base.OUT/'payload.json',*map(Path,r.read(OUT/'parent-frame.json')['files']),*OUT.glob('*.json')]
    files += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'src/a1_intent_routing/bgp_decision_table.py',ROOT/'src/a1_intent_routing/bgp_obligations.py',ROOT/'src/a1_intent_routing/bgp_offline_policy_probes.py']
    r.save(OUT/'manifest.json',{'version':VERSION,'scope':'structured-public-predicate dev diagnostic;not Vietnamese primary or standardA2','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':old['parent_sha256'],'delta':'Typed source-availability/export-forbidden predicates from public specification and physical topology;no oracle/reference/config solution','files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n');print('Typed public predicates prepared',json.dumps(context))

def run():
    check();old_out=generation.OUT;old_check=generation.check
    generation.OUT=OUT;generation.check=check
    try:generation.run()
    finally:generation.OUT=old_out;generation.check=old_check
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Typed public predicates hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
