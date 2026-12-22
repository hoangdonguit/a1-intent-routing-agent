"""Grade exactly one saved diagnostic patch; no generation or retry."""
import sys,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import fresh_bgp_dev as r
import continue_fresh_bgp_global as prior
import bgp_global_policy_probe as probe
from a1_intent_routing import bgp_global_atomic as codec
from a1_intent_routing.run_lock import acquire
OUT=ROOT/'runs/bgp-global-policy-lab-20261207-01'
def prepare():
 if OUT.exists():raise RuntimeError('Preserve output')
 summary=r.read(probe.OUT/'summary.json')
 if summary.get('gate')!='codec_render_only' or summary['status']!='pass':raise RuntimeError('No valid saved candidate')
 state=r.read(prior.OUT/'state.json');c=state['cases'][prior.CID];parent,frame=r.assert_parent(c)
 binding=r.read(probe.OUT/'binding.json');patch=r.read(probe.OUT/'patch.json')
 if binding!=r.admission.bind(parent,c['parent_id']):raise RuntimeError('Stale binding')
 candidate=codec.apply(parent,patch);h=r.admission.ir_hash(candidate)
 early=h==r.admission.ir_hash(parent) or h in c['seen']
 if early or candidate!=r.read(probe.OUT/'candidate-ir.json'):raise RuntimeError('Replay candidate mismatch')
 configs=r.atomic.render(candidate,r.public_data(prior.CID)[3])
 for n,text in configs.items():
  if (probe.OUT/'configs'/(n+'.conf')).read_text()!=text:raise RuntimeError('Config mismatch')
 files=[Path(__file__),ROOT/'ops/run_bgp_global_policy_lab.sh',prior.OUT/'manifest.json',prior.OUT/'state.json',Path(c['parent_frame']),Path(c['parent_ir']),*map(Path,frame['files']),*probe.OUT.rglob('*.json'),*probe.OUT.rglob('*.conf')]
 files += [ROOT/p for p in r.verified.GRADERS]
 files += [ROOT/'src/a1_intent_routing/bgp_global_atomic.py',ROOT/'tests/test_bgp_global_atomic.py']
 OUT.mkdir();r.save(OUT/'manifest.json',{'scope':'one saved root-feedback candidate;not primary/Control score','candidate':str(probe.OUT/'candidate-ir.json'),'source_parent':c['parent_ir'],'source_frame':c['parent_frame'],'target_keys':r.flow.target_keys(frame),'case_scope':r.case_scope(prior.CID),'files':{str(p):r.sha(p) for p in files if p.is_file()}})
 (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n')
 print('Saved model patch/config and parent hashes verified;zero generation')
def check():
 if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest changed')
 m=r.read(OUT/'manifest.json')
 for path,digest in m['files'].items():
  if r.sha(Path(path))!=digest:raise RuntimeError('Source changed:'+path)
 if m['case_scope']!=r.case_scope(prior.CID):raise RuntimeError('Grader/public scope changed')
 return m
def run():
 m=check()
 if os.geteuid()!=0:raise RuntimeError('sudo required for lab')
 with acquire(ROOT):
  if (OUT/'run-started.json').exists():raise RuntimeError('Saved evaluation already started;review before retry')
  r.save(OUT/'run-started.json',{'started_ns':time.time_ns()})
  session=OUT/('session-'+str(time.time_ns()));session.mkdir()
  result={'status':'environment_error','model_calls':0,'restore':{'status':'pending'}}
  try:
   subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
   r.clean(session/'clean.log')
   candidate=r.read(m['candidate']);d=session/'candidate';d.mkdir();r.save(d/'candidate-ir.json',candidate)
   report,frame=r.grade(prior.CID,candidate,d);r.save(d/'frame.json',frame)
   before=r.read(m['source_frame']);decision=r.admission.decide(before,frame,m['target_keys'])
   r.save(d/'admission.json',decision)
   result.update(status=report['status'],result=str(d/'result.json'),admission=decision,
    parent_promoted=False,note='Diagnostic only; no parent checkpoint or primary is written even if admissible')
  except Exception as exc:result['error']=str(exc)
  finally:
   try:r.clean(session/'restore.log');result['restore']={'status':'pass','session':str(session)}
   except Exception as exc:result['restore']={'status':'environment_error','error':str(exc),'session':str(session)}
   r.save(OUT/'summary.json',result)
  print('Result',result['status'],'restore',result['restore']['status'],'summary',OUT/'summary.json')
if __name__=='__main__':
 action=sys.argv[1] if len(sys.argv)>1 else 'run'
 if action=='prepare':prepare()
 elif action=='check':check();print('Saved model patch/config and parent hashes verified;zero generation')
 elif action=='run':run()
 else:raise SystemExit('Use prepare/check/run')
