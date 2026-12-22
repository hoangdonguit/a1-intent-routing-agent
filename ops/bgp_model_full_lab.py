"""One native evaluation of saved staged-model proposal; zero generation."""
import sys,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'ops')]
import bgp_host_source_study as study
import continue_fresh_bgp_global as historical
from a1_intent_routing import bgp_patch_acceptance as admission,bgp_parent_target_witnesses as bridge
from a1_intent_routing.run_lock import acquire
r=study.r
OUT=ROOT/'runs/bgp-model-full-lab-20261207-01'

def calibrate_parent_targets():
    # Repackage actual offline API responses only to exercise witness mapping.
    # Explicitly incomplete: cannot be promoted or treated as a native pass.
    folder=OUT/'offline-witness-calibration';folder.mkdir()
    before=r.read(study.OUT/'parent-frame.json');proof=r.read(study.OUT/'offline/export-policy-probes.json')
    r.save(folder/'bindings.json',proof['bindings']);checks=[];observations={}
    for index,item in enumerate(proof['checks']):
        p=folder/('policy-'+str(index)+'.json')
        r.save(p,{'binding':item['binding'],'direction':'out','input_prefix':item['prefix'],'rows':item['raw']})
        prop=('export_policy:' if item['required_policy_assertion'] else 'policy_probe:')+item['peer_ip']+':'+item['prefix']
        check={'device':item['node'],'property':prop,'property_id':item['node']+':'+prop,'expected':item['expected'],'observed':item['observed'],'status':item['status'],'evidence':[str(folder/'bindings.json'),str(p)]}
        checks.append(check)
        if item['required_policy_assertion']:
            key=admission.property_key(before['scope'],'bgp_export_tester',check);observations[key]={'key':key,'tool':'bgp_export_tester',**check,'quality':'verified'}
    report={'scope':'offline shape calibration,not native grader result','reports':[{'tool':'batfish_verifier','status':'pass'},{'tool':'bgp_export_tester','status':proof['status'],'checks':checks}]}
    r.save(folder/'result.json',report)
    frame=admission.seal({'scope':before['scope'],'ir_sha256':r.read(study.OUT/'summary.json')['candidate_sha256'],'grader_status':'environment_error','full_pass':False,'observations':observations,'blocked':['offline_calibration_missing_native_checks'],'files':{str(p):r.sha(p) for p in folder.glob('*.json')},'result':str(folder/'result.json')})
    r.save(folder/'frame-original.json',frame);aligned=bridge.align(before,frame);r.save(folder/'frame-aligned.json',aligned)
    targets=[key for key,c in before['observations'].items() if c['tool']=='bgp_export_tester' and c['status']=='fail' and c['property'].startswith('export_policy:')]
    decision=admission.decide(before,aligned,targets);r.save(folder/'admission.json',decision)
    if len(targets)!=14 or len(decision['target_progress'])!=14 or decision['promote'] or aligned['full_pass'] or aligned['parent_target_witness_bridge']['errors']:raise RuntimeError('Historical OUT witness calibration failed')
    r.save(folder/'summary.json',{'status':'pass','actual_mapped_OUT_targets':14,'added_lineage_witnesses':len(aligned['parent_target_witness_bridge']['added_target_keys']),'native_acceptance':False,'guard_rejected_missing_native':not decision['promote'],'source':str(study.OUT/'offline/export-policy-probes.json')})

def prepare():
    if OUT.exists():raise RuntimeError('Preserve native run')
    study.check();phase=r.read(study.OUT/'outcome.json')
    if phase['status']!='offline_ready_for_one_native_lab':raise RuntimeError('Offline prerequisites not passed')
    before=r.read(study.OUT/'parent-frame.json');parent=r.read(study.OUT/'parent-ir.json')
    if not admission.verify_snapshot(before):raise RuntimeError('Parent proof drift')
    patch=r.read(study.OUT/'patch.json');candidate,early=admission.propose(parent,patch,r.read(study.OUT/'binding.json'),r.read(study.OUT/'seen-before.json'))
    if early or candidate!=r.read(study.OUT/'candidate-ir.json'):raise RuntimeError('Patch replay mismatch')
    configs=r.atomic.render(candidate,r.public_data('dev_ebgp_prefix_02')[3])
    if configs!={p.stem:p.read_text() for p in (study.OUT/'configs').glob('*.conf')}:raise RuntimeError('Config mismatch')
    OUT.mkdir();calibrate_parent_targets()
    files=[Path(__file__),ROOT/'ops/run_bgp_model_full_lab.sh',ROOT/'src/a1_intent_routing/bgp_parent_target_witnesses.py',ROOT/'tests/test_bgp_parent_target_witnesses.py',*study.OUT.rglob('*.json'),*study.OUT.rglob('*.conf'),*OUT.rglob('*.json'),*map(Path,before['files'])]
    for source in [study,study.source,study.source.source]:
        files += [source.OUT/'manifest.json',source.OUT/'summary.json',source.OUT/'raw-response.json',source.OUT/'payload.json']
    files += [ROOT/p for p in r.verified.GRADERS]+[ROOT/'src/a1_intent_routing/bgp_patch_acceptance.py',ROOT/'src/a1_intent_routing/bgp_object_transaction.py']
    r.save(OUT/'manifest.json',{'version':'staged-model-native-target-witness-v1','scope':'one saved staged-model BGP02 candidate;not primary or standardA2 score','candidate':str(study.OUT/'candidate-ir.json'),'parent_frame':str(study.OUT/'parent-frame.json'),'parent_ir':str(study.OUT/'parent-ir.json'),'parent_sha256':admission.ir_hash(parent),'candidate_sha256':admission.ir_hash(candidate),'case_scope':r.case_scope('dev_ebgp_prefix_02'),'model_calls':0,'native_deploy_ceiling':1,'target_bridge':bridge.VERSION,'files':{str(p):r.sha(p) for p in files if p.is_file()}})
    (OUT/'manifest.sha256').write_text(r.sha(OUT/'manifest.json')+'\n');print('Saved staged model candidate verified;all offline checks passed;one native deploy,0 model calls')

def check():
    m=r.read(OUT/'manifest.json')
    if r.sha(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().strip():raise RuntimeError('Manifest drift')
    for p,h in m['files'].items():
        if r.sha(Path(p))!=h:raise RuntimeError('Frozen evidence/source changed:'+p)
    if r.case_scope('dev_ebgp_prefix_02')!=m['case_scope']:raise RuntimeError('Grader/public scope changed')
    return m

def clean(log):
    with log.open('x') as f:
        for script in ('six_lab.py','lab.py'):subprocess.run([sys.executable,str(ROOT/'scripts'/script),'destroy'],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=180)

def run():
    m=check()
    if os.geteuid()!=0:raise RuntimeError('Terminal sudo required')
    with acquire(ROOT):
        if (OUT/'run-started.json').exists():raise RuntimeError('Native attempt already started;no retry')
        r.save(OUT/'run-started.json',{'native_attempts':1,'model_calls':0});session=OUT/('session-'+str(time.time_ns()));session.mkdir()
        summary={'scope':m['scope'],'model_calls':0,'native_attempts':1,'status':'environment_error','full_pass':False,'historical_parent_changed':False,'restore':{'status':'pending'}}
        try:
            subprocess.run([sys.executable,str(ROOT/'scripts/batfish_health.py'),'--query','--out',str(session/'health')],check=True,timeout=180)
            clean(session/'clean.log');d=session/'candidate';d.mkdir();candidate=r.read(m['candidate']);r.save(d/'candidate-ir.json',candidate)
            report,frame=r.grade('dev_ebgp_prefix_02',candidate,d);r.save(d/'frame-original.json',frame)
            before=r.read(m['parent_frame']);targets=r.flow.target_keys(before)
            original_decision=admission.decide(before,frame,targets);r.save(d/'admission-original-identity.json',original_decision)
            aligned=bridge.align(before,frame);r.save(d/'frame-target-aligned.json',aligned);decision=admission.decide(before,aligned,targets);r.save(d/'admission.json',decision)
            full=report['status']=='pass' and decision['promote'] and decision['full_pass']
            summary.update(status=report['status'],result=str(d/'result.json'),full_pass=full,admission=decision,target_witness_bridge=aligned['parent_target_witness_bridge'])
            if full:
                r.save(OUT/'accepted-parent.json',{'scope':'diagnostic checkpoint only;historical source state unchanged','ir':str(d/'candidate-ir.json'),'ir_sha256':admission.ir_hash(candidate),'frame':str(d/'frame-target-aligned.json'),'frame_sha256':r.sha(d/'frame-target-aligned.json'),'full_pass':True});summary['accepted_checkpoint']=str(OUT/'accepted-parent.json')
        except Exception as exc:summary['error']=str(exc)
        finally:
            try:clean(session/'restore.log');summary['restore']={'status':'pass','session':str(session),'scope':'project labs stopped'}
            except Exception as exc:summary['restore']={'status':'environment_error','error':str(exc),'session':str(session)}
            r.save(OUT/'summary.json',summary)
        print('Native result',summary['status'],'full_pass',summary['full_pass'],'restore',summary['restore']['status'],'summary',OUT/'summary.json')
if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'run'
    if action=='prepare':prepare()
    elif action=='check':check();print('Saved model/full-grader hashes verified;zero generation')
    elif action=='run':run()
    else:raise SystemExit('Use prepare/check/run')
