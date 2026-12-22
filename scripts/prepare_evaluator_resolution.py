"""Offline nine-error audit and exact 76-trial recovery plan; no model/solver/lab."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.batfish import snapshot
from a1_intent_routing.benchmark import load_public
from a1_intent_routing.one_pass import parse_configs
from a1_intent_routing.verifiers import parse_bgp_summary, prefix_check_ready
PRIMARY=ROOT/'runs/evaluation-official-structured-continuation-02'


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hashes(d):return {p.name:sha(p) for p in sorted(Path(d).glob('*.conf'))}
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def rel(p):return str(Path(p).resolve().relative_to(ROOT))


def nine_errors(out):
    rows=[];pairs=[]
    for cid,round_index in [('evaluation_static_05',2),('evaluation_ebgp_prefix_01',1),('evaluation_ebgp_prefix_03',1)]:
        public,_,topology,_=load_public(ROOT,cid,'evaluation');oracle=read(ROOT/f'data/benchmark/evaluation/{cid}/oracle.json')
        for repeat in range(3):
            label=f'{cid}-A2-{repeat}';d=(PRIMARY/label).resolve()/f'round-{round_index}';evaluation=read(d/'record.json')['evaluation'];reports={x['tool']:x for x in evaluation['reports']}
            rebuilt=snapshot(topology,{p.stem:p for p in (d/'candidate').glob('*.conf')},out/'wrapper'/label)
            original=d/'evaluation/batfish/snapshot'
            original_hashes={str(p.relative_to(original)):sha(p) for p in original.rglob('*') if p.is_file()}
            rebuilt_hashes={str(p.relative_to(rebuilt)):sha(p) for p in rebuilt.rglob('*') if p.is_file()}
            assert original_hashes==rebuilt_hashes
            row={'case_id':cid,'method':'A2','repeat':repeat,'repair_index':round_index,'status':evaluation['status'],
                 'tool_statuses':{k:x['status'] for k,x in reports.items()},'record':rel(d/'record.json'),
                 'candidate_hashes':hashes(d/'candidate'),'snapshot_rebuilt_byte_equal':True,
                 'affected_checks':[{'property':c['property'],'device':c.get('device'),'observed':c['observed'],'evidence':c['evidence']} for c in evaluation.get('checks',[]) if c['status']=='environment_error'],
                 'disagreement_properties':[x['property_id'] for x in evaluation.get('disagreements',[])],
                 'classification':'unrecognized_pinned_Batfish_grammar' if reports['batfish_verifier']['status']=='environment_error' else 'unresolved_model_vs_unconverged_lab',
                 'python_output_loss_found':False}
            if cid.endswith('03'):
                neighbor_path=d/'evaluation/lab/converged-neighbors.json';neighbors=read(neighbor_path)
                assert all(parse_bgp_summary(raw)==raw.get('ipv4Unicast',raw) for raw in neighbors.values())
                lab_report=reports['lab_ping_tester'];convergence=next(c for c in lab_report['checks'] if c['property']=='convergence')
                row['convergence']={k:convergence['observed'][k] for k in ['protocol_ready','timeout','stable_kernel_fib']}
                row['convergence_evidence']=convergence['evidence'];row['same_input_policy']=public['specification']['bgp']
                row['policy_note']='No deny-export hosts in this case; intended IPv4/eBGP prefixes equal. FRR runtime policy gates peers; Batfish wrapper uses Cumulus grammar/equilibrium. No joint converged-state proof.'
                for disagreement in evaluation['disagreements']:
                    lab,bf=sorted(disagreement['observations'],key=lambda x:x['tool'],reverse=True)
                    assert lab['tool']=='lab_ping_tester' and bf['tool']=='batfish_verifier'
                    record={'trial':label,'property_id':disagreement['property_id'],'lab_status':lab['status'],'batfish_status':bf['status'],'lab_evidence':lab['evidence'],'batfish_evidence':bf['evidence']}
                    if ':prefix:' in disagreement['property_id']:
                        assert lab['expected']==bf['expected'];req=lab['expected']
                        command=read(lab['evidence'][0]);rib=read_stdout(command)
                        assert rib.get(req['prefix'],[])==lab['observed']
                        assert prefix_check_ready({req['node']:rib},req)==False
                        frame=read(bf['evidence'][0]);selected=[r for r in frame if r['Node'].lower()==req['node'].lower() and r['Network']==req['prefix']]
                        assert selected==bf['observed'];record.update(expected=req,raw_Frr_entries_equal_report=True,raw_Batfish_rows_equal_report=True,same_prefix_protocol_and_presence=True)
                    else:
                        index=int(disagreement['property_id'].split(':')[1]);flow=oracle['checks'][index];frame=read(bf['evidence'][0])
                        assert any(f"{flow['source']['ip']}->{flow['destination']['ip']}" in r['Flow'] and 'start='+flow['source']['node'].lower() in r['Flow'] for r in frame)
                        command=read(lab['evidence'][0]);argv=command['argv'];assert flow['destination']['ip']==argv[-1] and flow['source']['interface']==argv[argv.index('-I')+1] and argv[2].endswith('-'+flow['source']['node'])
                        record.update(traffic=flow,lab_ping_argv=argv,same_direction_and_IPs=True,lab_measures='directed receiver capture, round-trip ping diagnostic',batfish_measures='ICMP forward reachability in computed model')
                    pairs.append(record)
            rows.append(row)
    assert len(rows)==9 and len(pairs)==63
    save(out/'nine-errors.json',rows);save(out/'property-alignment.json',pairs)
    return rows


def read_stdout(command):return json.loads(command['stdout'])


def recovery(out):
    manifest=read(PRIMARY/'manifest.json');settings=manifest['settings'];rows=[];plans=[]
    live=read(ROOT/'results/official-evaluator-audit-20261112/live-replay-review.json')
    supplementary={r['label']:r for r in live['results'] if r['kind']=='candidate'}
    live_plan=read(ROOT/'runs/evaluation-evaluator-replay-live-20261112-01/plan.json')
    compatible=all(Path(p).is_file() and sha(p)==h for p,h in live_plan['protected'].items()) and all((ROOT/p).is_file() and sha(ROOT/p)==h for p,h in live_plan['code_hashes'].items())
    for summary in read(PRIMARY/'results.json'):
        if summary['status']!='environment_error':continue
        name=f"{summary['case_id']}-{summary['method']}-{summary['repeat']}";d=(PRIMARY/name).resolve();rounds=summary.get('rounds',[])
        terminal=read(rounds[-1]) if rounds else {'evaluation':summary['evaluation']};evaluation=terminal['evaluation']
        checks=evaluation.get('checks',[]) or [c for r in evaluation.get('reports',[]) for c in r['checks']]
        if not any(c.get('property')=='batfish_environment' and 'Connection refused' in str(c.get('observed')) for c in checks):continue
        source=Path(rounds[-1]).parent/'candidate' if rounds else d/'candidate';_,_,t,_=load_public(ROOT,summary['case_id'],'evaluation');expected={n.name+'.conf' for n in t.nodes if n.kind=='router'}
        missing=[];config_hashes=hashes(source)
        if set(config_hashes)!=expected:missing.append('incomplete_router_configs')
        evaluated=source.parent/'evaluation/configs' if rounds else d/'verification/configs'
        if config_hashes!=hashes(evaluated):missing.append('candidate_differs_from_original_evaluated_configs')
        if summary['method']=='B0':
            for f in ['record.json','model.json','mapping.json','solver.log','topology.logic','requirements.logic']:
                if not (d/f).is_file():missing.append(f)
            terminal_round=None;remaining=0;raw_equal=None
        else:
            terminal_round=terminal['repair_index'];remaining=5-terminal_round if summary['method'] in ('A1','A2') else 0
            if [read(f)['repair_index'] for f in rounds]!=list(range(terminal_round+1)):missing.append('noncontiguous_round_records')
            for f in rounds:
                for n in ['request.json','raw-response.json']:
                    if not (Path(f).parent/n).is_file():missing.append(str(Path(f).parent/n))
            parsed=parse_configs(read(source.parent/'raw-response.json'),sorted(x.removesuffix('.conf') for x in expected))
            raw_equal=all(parsed[n]==(source/(n+'.conf')).read_text() for n in parsed)
            if not raw_equal:missing.append('raw_response_candidate_mismatch')
        known=supplementary.get(name);action='candidate_regrade_without_solver_model' if summary['method'] in ('B0','B1') else 'candidate_diagnostic_then_full_trial_if_nonpass_and_authorized'
        row={'case_id':summary['case_id'],'method':summary['method'],'repeat':summary['repeat'],'terminal_repair_index':terminal_round,'remaining_repairs':remaining,
            'source':str(source),'parent_summary':str(d/'summary.json'),'parent_record':rounds[-1] if rounds else str(d/'summary.json'),
            'parent_results_sha256':sha(PRIMARY/'results.json'),'candidate_hashes':config_hashes,'router_set_complete':set(config_hashes)==expected,
            'original_evaluated_configs_equal':config_hashes==hashes(evaluated),'raw_response_candidate_equal':raw_equal,'missing_artifacts':missing,'action':action,
            'existing_sensitivity_status':known['actual_status'] if known else None,'existing_sensitivity_result':known['result'] if known else None,
            'existing_sensitivity_result_sha256':sha(known['result']) if known else None,
            'existing_sensitivity_reusable':bool(known and compatible and hashes(Path(known['result']).parent/'configs')==config_hashes),
            'usage':'separate sensitivity endpoint linked to original case/method/repeat; never additional repeat or primary replacement'}
        rows.append(row)
        if summary['method'] in ('A1','A2'):
            output=ROOT/'runs/evaluation-structured-whole-trial-sensitivity-20261113-01'/name
            command=[str(ROOT/'runs/batfish-venv/bin/python'),str(ROOT/'scripts/run_benchmark.py'),'--split','evaluation','--method',summary['method'],'--case',summary['case_id'],'--repeat','1','--input-mode','structured','--prompt-version','frr-system-v1','--output-budget','2048','--reference-evidence','runs/evaluation-controls-official-01/references','--fault-evidence','runs/evaluation-controls-official-01/faults/summary.json','--out',str(output)]
            plans.append({'parent_trial':name,'parent_repeat':summary['repeat'],'local_repeat':0,'comparison_identity':'parent case/method/repeat; local repeat0 is a rerun attempt, never a new repeat','command':command,'manifest_preflight_command':command+['--manifest-only'],'authorization':'not_authorized_to_execute; group/freeze decision pending','reason':'infrastructure interruption stopped repairs; rerun complete independent trajectory, max6 generations; no continuation from saved round'})
    assert len(rows)==76 and collections.Counter(r['method'] for r in rows)=={'B0':18,'B1':18,'A1':18,'A2':22}
    from replay_dev_env_audit import code_hashes
    from replay_official_evaluator import protected
    save(out/'recovery-plan.json',{'execution_code_hashes':code_hashes(),'execution_protected':protected(),'primary_results_sha256':sha(PRIMARY/'results.json'),'index_sha256':sha(ROOT/'.git/index'),'settings':settings,'inputs':rows,'model_calls_permitted':False})
    save(out/'whole-trial-commands-not-authorized.json',plans)
    group_commands=[]
    for group in ('B0','B1','agents'):
        group_commands.append({'group':group,'command':[str(ROOT/'runs/batfish-venv/bin/python'),str(ROOT/'scripts/regrade_saved_trials.py'),'--plan',str(out/'recovery-plan.json'),'--group',group,'--out',str(ROOT/f'runs/evaluation-structured-regrade-{group.lower()}-20261113-01')],'scope':'saved candidate only; no model/solver; sensitivity, not new repeat','execution':'prepared only; not executed this turn'})
    save(out/'candidate-regrade-group-commands.json',group_commands)
    flat=[{k:(json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in r.items()} for r in rows]
    with (out/'recovery-plan.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
    return {'trials':76,'by_method':dict(collections.Counter(r['method'] for r in rows)),'missing_artifact_trials':sum(bool(r['missing_artifacts']) for r in rows),'missing_future_repairs':sum(r['remaining_repairs'] for r in rows),'known_sensitivity':{r['case_id']+'-'+r['method']+'-'+str(r['repeat']):r['existing_sensitivity_status'] for r in rows if r['existing_sensitivity_status']}}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rows=nine_errors(out);summary=recovery(out);summary['nine_errors_reviewed']=len(rows);summary['grading_changes']=[];save(out/'summary.json',summary);print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
