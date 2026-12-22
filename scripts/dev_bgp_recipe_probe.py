"""Two dev-only initial generations, positive grammar/public physical facts.

Engineering recipe diagnostic, not a single-factor causal test or full campaign.
No oracle/reference in payload. No lab; all-tool acceptance remains separate.
"""
import argparse
import json
from pathlib import Path

from dev_remediation_pilot import ROOT, read, save, sha, generation, pilot
from a1_intent_routing.benchmark import model_request, effective_settings
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.run_lock import acquire
from a1_intent_routing.topology_view import router_endpoint_view, bgp_peer_view, bgp_host_lan_view


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--prepare-only',action='store_true')
    parser.add_argument('--recipe',choices=['v5','v6','v7','v8','v9'],default='v5')
    args=parser.parse_args()
    with acquire(ROOT):
        settings=effective_settings(read(ROOT/'configs/experiment-v2.json'),3072,12288)
        settings['generation_timeout_seconds']=900
        prompt=ROOT/'prompts'/{'v5':'frr-bgp-v5-positive-facts.txt','v6':'frr-bgp-v6-peer-facts.txt','v7':'frr-bgp-v7-export-policy.txt','v8':'frr-bgp-v8-host-lans.txt','v9':'frr-bgp-v9-deny-sequence.txt'}[args.recipe]
        branches=[]
        for cid in ['dev_ebgp_prefix_01','dev_ebgp_prefix_02']:
            public,topology,payload=model_request(ROOT,cid,'dev','vietnamese',settings,system_prompt=prompt.read_text())
            assert public['task_group']=='ebgp_prefix'
            body=json.loads(payload['messages'][1]['content'])
            assert not {'oracle','solution','specification','reference_configs','prefix_checks'}.intersection(body)
            body['topology']=(router_endpoint_view(body['topology']) if args.recipe=='v5' else (bgp_host_lan_view(body['topology'],body['fixed_asns']) if args.recipe in ('v8','v9') else bgp_peer_view(body['topology'],body['fixed_asns'])))
            payload['messages'][1]['content']=json.dumps(body,ensure_ascii=False,separators=(',',':'))
            branches.append({'case_id':cid,'routers':[n.name for n in topology.nodes if n.kind=='router'],'payload':payload})
        if args.prepare_only:
            guard=ContextGuard(ROOT)
            for branch in branches:
                if not guard.measure(branch['payload'])['within_budget']:
                    raise RuntimeError('Initial recipe request exceeds context: '+branch['case_id'])
            print('Prepared',len(branches),'dev initial requests; no generation or output created')
            return
        args.out.mkdir(parents=True,exist_ok=False)
        save(args.out/'plan.json',{'scope':'2dev initial generations, one percase; new composite recipe, no official or full-method success claim',
             'changes':['BGP-only positive grammar','equivalent public physical endpoint view'],
             'recipe':args.recipe,'settings':settings,'prompt_sha256':sha(prompt),'branches':branches,
             'source_sha256':{str(p):sha(p) for p in [Path(__file__).resolve(),ROOT/'scripts/dev_remediation_pilot.py',*sorted((ROOT/'src').rglob('*.py'))]}})
        rows=[];error=None
        try:
            client=OllamaClient(settings['endpoint']);pre=args.out/'model-preflight';pre.mkdir()
            pilot.check_model(client,pre)
            require_batfish(ROOT,args.out/'batfish-readiness')
            guard=ContextGuard(ROOT)
            for branch in branches:
                directory=args.out/branch['case_id']
                _,record=generation(branch,branch['payload'],directory,client,guard,timeout=900)
                rows.append({'case_id':branch['case_id'],'status':record['evaluation']['status'],'gate':record['evaluation'].get('gate'),
                             'tool_statuses':{r['tool']:r['status'] for r in record['evaluation'].get('reports',[])},
                             'metrics':record['metrics'],'http_seconds':record['http_seconds'],'record':str((directory/'record.json').resolve())})
                save(args.out/'progress.json',rows);print(rows[-1],flush=True)
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}'
            raise
        finally:
            save(args.out/'summary.json',{'scope':'dev recipe diagnostic; no lab applied','planned':2,'completed_responses':len(rows),
                 'records':rows,'first_error':error,'full_case_acceptance':False})


if __name__=='__main__':
    main()
