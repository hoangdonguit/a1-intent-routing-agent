"""One input ablation: same table/model/options, omit failed routing choices.

This is fresh scoped replacement from public facts, not standard A2 feedback.
Actual parent remains private to the runner and unchanged atomic/pre-post gate.
"""
import sys,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_decision_table_study as control
r=control.r
OUT=ROOT/'runs/bgp-table-public-facts-20261207-01'
def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Source drift:'+p)
    return m

def prepare():
    if OUT.exists():raise RuntimeError('Preserve diagnostic')
    old=control.check();parent=r.read(control.OUT/'parent-ir.json');frame=r.read(control.OUT/'parent-frame.json')
    if not control.admission.verify_snapshot(frame) or control.admission.ir_hash(parent)!=old['parent_sha256']:raise RuntimeError('Parent invalid')
    payload=deepcopy(r.read(control.OUT/'payload.json'));binding=r.read(control.OUT/'binding.json')
    fixed=[{'id':n['id'],'asn':n['asn'],'peers':[{k:p[k] for k in ('id','address','remote_as','ipv4')} for p in n['peers']]} for n in parent['devices']]
    payload['messages'][-2]['content']=json.dumps({'parent_id':binding['parent_id'],'parent_sha256':binding['parent_sha256'],'fixed_parent_metadata':fixed,'scope':'The runner retains the actual parent. Existing policy/originate choices are deliberately withheld in this diagnostic. Return a complete new table of your own decisions.'},separators=(',',':'))
    # Exactly the same schema/options/system/public input/final obligation feedback.
    original=r.read(control.OUT/'payload.json')
    for k in ('model','options','format','think','keep_alive'):
        if payload[k]!=original[k]:raise RuntimeError('Unexpected treatment change:'+k)
    if payload['messages'][0]!=original['messages'][0] or payload['messages'][1]!=original['messages'][1] or payload['messages'][-1]!=original['messages'][-1]:raise RuntimeError('Unexpected message changes')
    context=r.CorrectedGuard().measure(payload)
    if not context['within_budget']:raise RuntimeError('Context overflow')
    OUT.mkdir()
    for name in ('parent-ir.json','parent-frame.json','parent-ledger.json','binding.json'):
        r.save(OUT/name,r.read(control.OUT/name))
    seen=r.read(control.OUT/'seen-before.json');seen.append(control.admission.ir_hash(r.read(control.OUT/'candidate-ir.json')));r.save(OUT/'seen-before.json',list(dict.fromkeys(seen)))
    r.save(OUT/'payload.json',payload);r.save(OUT/'context.json',context);r.save(OUT/'feedback.json',r.read(control.OUT/'feedback.json'))
    files=[Path(__file__),ROOT/'ops/bgp_decision_table_study.py',ROOT/'src/a1_intent_routing/bgp_decision_table.py',control.OUT/'manifest.json',control.OUT/'payload.json',control.OUT/'summary.json',control.OUT/'candidate-ir.json',*map(Path,frame['files']),*OUT.glob('*.json')]
    files += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'ops/bgp_obligation_study.py',ROOT/'src/a1_intent_routing/bgp_obligations.py',ROOT/'src/a1_intent_routing/bgp_offline_policy_probes.py',ROOT/'src/a1_intent_routing/bgp_object_transaction.py']
    r.save(OUT/'manifest.json',{'version':'bgp-table-public-facts-ablation-v1','scope':'one diagnostic input ablation,not primary/standardA2','model':old['model'],'model_digest':old['model_digest'],'options':payload['options'],'call_ceiling':1,'parent_sha256':old['parent_sha256'],'control':str(control.OUT),'delta':'Only assistant parent representation: fixed verified peer metadata,failed policy/originate choices withheld. Context length changes accordingly. No causal/general superiority claim from one call.','files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n');print('Public facts treatment prepared',json.dumps(context))

def run():
    check();old_out=control.OUT;old_check=control.check
    control.OUT=OUT;control.check=check
    try:control.run()
    finally:control.OUT=old_out;control.check=old_check
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Public facts treatment hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
