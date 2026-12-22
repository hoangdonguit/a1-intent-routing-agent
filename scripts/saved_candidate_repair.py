"""Diagnostic one-repair comparison on two preselected frozen dev candidates.

Uses existing repair_messages, trajectory and evaluator. Not a benchmark resume
or a full A1/A2 trajectory; at most four new generation calls, no retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from benchmark_evaluator import ROOT, evaluate, v
from run_benchmark import SETTINGS, pilot
from replay_dev_env_audit import check_other_runners, check_dependencies, code_hashes, external_inventory
from a1_intent_routing.agent import trajectory, save
from a1_intent_routing.benchmark import select_prompt, model_request
from a1_intent_routing.context import ContextGuard, repair_messages
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.verifiers import Evidence

SOURCES=(('dev_ebgp_prefix_01',0,'vtysh_parser'),('dev_ebgp_prefix_02',1,'daemon_load'))
HISTORY=ROOT/'runs/dev-qwen-frr-syntax-treatment-01'


def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def config_hashes(path):return {p.name:sha(p) for p in sorted(Path(path).glob('*.conf'))}


def protected_hashes():
    paths=[ROOT/'.git/index',ROOT/'src/a1_intent_routing/one_pass.py',ROOT/'src/a1_intent_routing/context.py',ROOT/'src/a1_intent_routing/verifiers.py',ROOT/'scripts/benchmark_evaluator.py']
    folders=['prompts','configs','data/benchmark/dev','runs/dev-acceptance-v2-03',
             'runs/dev-qwen-output-budget-2048-01','runs/dev-qwen-output-budget-3072-01',
             'runs/dev-qwen-frr-syntax-control-01','runs/dev-qwen-frr-syntax-treatment-01',
             'runs/dev-one-repair-feedback-01']
    paths += [p for folder in folders for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)]
    return {str(p.relative_to(ROOT)):sha(p) for p in sorted(paths)}


def source_data(cid,index,property_name):
    directory=HISTORY/f'{cid}-A1-0'/f'round-{index}'
    record=read(directory/'record.json');request=read(directory/'request.json');response=read(directory/'raw-response.json')
    assert record['repair_index']==index and record['evaluation']['status']=='fail'
    assert sha(directory/'request.json')==record['request_sha256']
    configs=json.loads(response['message']['content'])['configs']
    assert len(configs)==6 and all((directory/'candidate'/f'{n}.conf').read_text()==text for n,text in configs.items())
    hashes=config_hashes(directory/'candidate');assert hashes==config_hashes(directory/'evaluation/configs')
    report=next(r for r in record['evaluation']['reports'] if r['tool']=='syntax_checker')
    errors=[e for e in record['evaluation']['errors'] if e['status']=='fail' and e['property']==property_name]
    assert errors
    text,selection,_=select_prompt(ROOT,'frr-system-v2-ebgp-syntax')
    _,topology,fresh=model_request(ROOT,cid,'dev','structured',SETTINGS,system_prompt=text)
    assert request['messages'][:2]==fresh['messages'] and request['options']==fresh['options']
    assert request['options']['num_ctx']==8192 and request['options']['num_predict']==2048
    evidence=[]
    for e in errors:
        assert all(Path(p).is_file() for p in e['evidence'])
        observation=e['observed']
        if property_name=='vtysh_parser':
            assert observation['returncode']==2 and 'Unknown command' in observation['stderr']
            commands=re.findall(r'% Unknown command\[\d+\]:\s*([^\n]+)',observation['stderr'])
            assert all(command.strip() in configs[e['device']] for command in commands)
            evidence.append({'device':e['device'],'property':property_name,'rejected_commands':[c.strip() for c in commands],'evidence':e['evidence']})
        else:
            assert observation['returncode']==13 and 'Can not configure the local system as neighbor' in observation['stdout']
            assert all(c['status']=='pass' for c in report['checks'] if c['property']=='vtysh_parser')
            local_ips=re.findall(r'^\s*ip address (\S+?)/\d+',configs[e['device']],re.M)
            rejected=re.findall(r'line:\s+neighbor (\S+) remote-as',observation['stderr'])
            assert rejected and all(ip in local_ips for ip in rejected)
            evidence.append({'device':e['device'],'property':property_name,'rejected_local_addresses':rejected,'evidence':e['evidence']})
    return {'case_id':cid,'source_round':index,'source_property':property_name,'directory':str(directory),
            'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in [directory/'record.json',directory/'request.json',directory/'raw-response.json',*sorted((directory/'candidate').glob('*.conf'))]},
            'candidate_hashes':hashes,'verified_errors':evidence,'prompt':selection},request,response,record,topology


def make_pair(cid,index,property_name,guard):
    source,request,response,record,topology=source_data(cid,index,property_name)
    initial=request['messages'][:2];branches=[]
    for method in ('A1','A2'):
        messages,selection=repair_messages(initial,response,method,record['evaluation'],request,guard)
        payload=deepcopy(request);payload['messages']=messages
        assert payload['messages'][:2]==initial and payload['messages'][2]['content']==response['message']['content']
        measured=guard.measure(payload)
        if not measured['within_budget']:raise RuntimeError('Prepared repair exceeds fixed context: '+cid+' '+method)
        if method=='A1':assert messages[-1]=={'role':'user','content':'FAIL'}
        else:
            feedback=json.loads(messages[-1]['content'])
            fail_errors=[e for e in record['evaluation']['errors'] if e['status']=='fail']
            # If the current builder drops/crops relevant information, fail preparation
            # instead of silently substituting handcrafted feedback.
            if not len(feedback['errors'])==len(fail_errors)==selection['errors_sent']==selection['errors_available']:
                raise RuntimeError('A2 builder omitted source errors before generation: '+cid)
            for actual,expected in zip(feedback['errors'],fail_errors):
                if not all(actual[k]==expected.get(k) for k in ('device','property','expected','observed','tool')):
                    raise RuntimeError('A2 builder cropped/changed recorded error details before generation: '+cid)
                assert actual['evidence']==expected['evidence'][:1]
        branches.append({'label':cid+'-'+method,'feedback_method':method,'case_id':cid,'source':source,
                         'payload':payload,'feedback_selection':selection,'context_preflight':measured,
                         'routers':[n.name for n in topology.nodes if n.kind=='router']})
    a,b=deepcopy(branches[0]['payload']),deepcopy(branches[1]['payload']);b['messages'][-1]=a['messages'][-1];assert a==b
    return branches


def run(plan,out):
    records=[];restore=[];error=None;mutated=False
    before=external_inventory();save(out/'inventory-before.json',before)
    try:
        check_dependencies(out)
        client=OllamaClient(SETTINGS['endpoint'])
        for branch in plan['branches']:
            directory=out/branch['label'];directory.mkdir()
            save(directory/'prepared-request.json',branch['payload'])
            pre=directory/'model-preflight';pre.mkdir();pilot.check_model(client,pre)
            metadata=read(pre/'model-preflight.json')
            if hashlib.sha256(metadata['show']['template'].encode()).hexdigest()!=read(ROOT/'configs/tokenizer.json')['ollama_template_sha256']:
                raise RuntimeError('Model template changed')
            mutated=True
            summary=trajectory(branch['feedback_method'],deepcopy(branch['payload']),branch['routers'],client,
                               lambda c,o:evaluate(branch['case_id'],'dev',c,o),directory/'generation',
                               timeout=300,context_guard=ContextGuard(ROOT),generation_limit=1)
            rounddir=directory/'generation/round-0'
            assert read(rounddir/'request.json')==branch['payload']
            hashes=config_hashes(rounddir/'candidate')
            row={'branch':branch['label'],'case_id':branch['case_id'],'feedback_method':branch['feedback_method'],
                 'official_benchmark':False,'source_round':branch['source']['source_round'],
                 'source_candidate_hashes':branch['source']['candidate_hashes'],
                 'source_property':branch['source']['source_property'],
                 'generation_calls':summary['generation_calls'],'repair_operations':summary['generation_calls'],
                 'status':summary['status'],'stop_reason':summary['stop_reason'],'cumulative':summary['cumulative'],
                 'candidate_changed':hashes!=branch['source']['candidate_hashes'] if hashes else None,
                 'engine_summary':str(directory/'generation/summary.json'),
                 'payload':str(rounddir/'request.json'),'response':str(rounddir/'raw-response.json'),
                 'record':str(rounddir/'record.json'),'evaluation':str(rounddir/'evaluation/result.json')}
            assert row['generation_calls']<=1
            save(directory/'summary.json',row);records.append(row);save(out/'results.json',records)
            print(branch['label'],row['status'],'calls',row['generation_calls'],flush=True)
            if row['status']=='environment_error':raise RuntimeError('First blocked diagnostic branch: '+branch['label'])
    except Exception as exc:error=str(exc)
    finally:
        if mutated:
            # Attempt both project restore steps; retain logs even if one fails.
            for label,script,action in [('six-destroy','six_lab.py','destroy'),('triangle-reset','lab.py','reset')]:
                try:
                    ev=Evidence(out/'restore'/label);r=ev.run([sys.executable,str(ROOT/'scripts'/script),action],timeout=600,check=False)
                    restore.append({'step':label,'exit_code':r.returncode,'evidence':ev.last,'stdout':r.stdout,'stderr':r.stderr})
                except Exception as exc:restore.append({'step':label,'exit_code':None,'error':str(exc)})
        integrity={'protected_unchanged':protected_hashes()==plan['protected_hashes'],'code_unchanged':code_hashes()==plan['code_hashes']}
        try:
            after=external_inventory();save(out/'inventory-after.json',after);integrity['other_resources_unchanged']=before==after
        except Exception as exc:integrity['other_resources_unchanged']=False;integrity['inventory_error']=str(exc)
        complete=error is None and len(records)==len(plan['branches']) and all(r['generation_calls']==1 for r in records) and len(restore)==2 and all(r['exit_code']==0 for r in restore) and all(integrity.values())
        save(out/'results.json',records)
        save(out/'summary.json',{'status':'completed' if complete else 'blocked','official_benchmark':False,
             'scope':plan['scope'],
             'first_error':error,'generation_calls':sum(r['generation_calls'] for r in records),'records':records,
             'restore':restore,'integrity':integrity})
        print('Summary:',out/'summary.json',flush=True)
    return 0 if complete else 2


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare-only',action='store_true');p.add_argument('--plan',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.prepare_only==bool(a.plan):p.error('Choose --prepare-only or --plan')
    out=a.out.resolve()
    if out.exists():p.error('Output exists; no overwrite/resume/retry')
    with acquire(ROOT):
        check_other_runners()
        guard=ContextGuard(ROOT);branches=[]
        for source in SOURCES:branches.extend(make_pair(*source,guard))
        if a.prepare_only:
            out.mkdir(parents=True)
            plan={'schema_version':1,'official_benchmark':False,'scope':'diagnostic one-repair only',
                  'interpreter':sys.executable,'max_generation_calls':4,'branches':branches,
                  'settings':SETTINGS,'prompt_catalog':read(ROOT/'prompts/variants.json'),
                  'protected_hashes':protected_hashes(),'code_hashes':code_hashes()}
            for b in branches:
                d=out/b['label'];d.mkdir();save(d/'request.json',b['payload']);save(d/'feedback-selection.json',b['feedback_selection'])
            save(out/'plan.json',plan)
            print(out/'plan.json');return 0
        plan=read(a.plan)
        if branches!=plan['branches'] or SETTINGS!=plan['settings'] or sys.executable!=plan['interpreter'] or code_hashes()!=plan['code_hashes'] or protected_hashes()!=plan['protected_hashes']:
            p.error('Prepared inputs/source/settings changed; create a new prepared plan')
        if plan.get('official_benchmark') is not False or plan.get('max_generation_calls')!=4:p.error('Wrong diagnostic scope')
        v.lab.require_root()
        out.mkdir(parents=True);save(out/'plan.json',plan)
        return run(plan,out)


if __name__=='__main__':sys.exit(main())
