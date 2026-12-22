"""One A2 repair per saved BGP dev candidate; separate diagnostic, no lab/full pass."""
import argparse
from copy import deepcopy
from pathlib import Path

from dev_remediation_pilot import ROOT, read, save, sha, generation, pilot
from a1_intent_routing.verifiers import SYNTAX_CHECKER_VERSION
from a1_intent_routing.context import ContextGuard, repair_messages
from a1_intent_routing.evaluator_health import require_batfish
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.run_lock import acquire


def calibration_feedback(calibration, cid, record):
    """Use exact-candidate real FRR calibration, never another seeded fault."""
    plan=read(calibration/'plan.json')
    summary=read(calibration/'summary.json')
    if summary.get('all_assertions_pass') is not True or plan.get('syntax_version')!=SYNTAX_CHECKER_VERSION or not plan.get('source_sha256'):
        raise ValueError('Calibration is not accepted for the current gate')
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:
            raise ValueError('Calibration source drift: '+name)
    entry=next(e for e in plan['entries'] if e['case_id']==cid and e['variant']=='saved_v8')
    configs=Path(entry['configs'])
    actual={p.name:sha(p) for p in configs.glob('*.conf')}
    input_hashes={str((ROOT/Path(name)).resolve()):digest for name,digest in plan['input_sha256'].items()}
    for path in configs.glob('*.conf'):
        if input_hashes.get(str(path.resolve()))!=sha(path):
            raise ValueError('Calibration input drift: '+str(path))
    if actual!=record['candidate_sha256']:
        raise ValueError('Calibration candidate differs from generation source')
    path=calibration/'checks'/cid/'saved_v8/syntax.json'
    report=read(path)
    if report.get('checker_version')!=SYNTAX_CHECKER_VERSION or report['status']!='fail':
        raise ValueError('Need a failing real FRR report from the current gate')
    errors=[dict(e,tool='syntax_checker') for e in report['errors']]
    if not errors or any(e['property']!='bgp_policy_references' for e in errors):
        raise ValueError('Unexpected calibration error class')
    for error in errors:
        if not error['evidence'] or not all(Path(p).is_file() for p in error['evidence']):
            raise ValueError('Calibration command evidence missing')
    return {'status':'fail','reports':[report],'errors':errors}, {'path':str(path.resolve()),'sha256':sha(path)}


def rechecked_tool_feedback(manifest_path, cid, record):
    manifest=read(manifest_path)
    if not manifest.get('source_sha256'):
        raise ValueError('Rechecked feedback has no source provenance')
    for name,digest in manifest['source_sha256'].items():
        if sha(name)!=digest:
            raise ValueError('Rechecked feedback source drift: '+name)
    entry=manifest['entries'][cid]
    if entry['candidate_sha256']!=record['candidate_sha256']:
        raise ValueError('Rechecked feedback does not match the saved candidate')
    path=Path(entry['result'])
    if entry.get('result_sha256') and sha(path)!=entry['result_sha256']:
        raise ValueError('Rechecked feedback result hash changed')
    evaluation=read(path)
    if evaluation['status']!='fail' or not evaluation.get('errors'):
        raise ValueError('Rechecked candidate must have observed failures')
    for error in evaluation['errors']:
        if not error.get('evidence') or not all(Path(p).is_file() for p in error['evidence']):
            raise ValueError('Rechecked error lacks real tool evidence')
    return evaluation,{'path':str(path.resolve()),'sha256':sha(path),'manifest':str(manifest_path.resolve()),'manifest_sha256':sha(manifest_path)}


def source_settings(source):
    seen=set()
    for _ in range(16):
        source=source.resolve()
        if source in seen:raise ValueError('Cycle in saved source ancestry')
        seen.add(source);plan=read(source/'plan.json')
        if 'settings' in plan:return plan['settings']
        if 'source' not in plan:raise ValueError('Missing generation settings in source ancestry')
        parent=Path(plan['source'])
        if plan.get('source_plan_sha256') and sha(parent/'plan.json')!=plan['source_plan_sha256']:
            raise ValueError('Saved source plan ancestry drift')
        source=parent
    raise ValueError('Source ancestry exceeds supported depth')


def prepare(source, guard, cases=None, explicit_repair=False, calibration=None, fresh_from_intent=False, rechecked_feedback=None):
    plan = read(source/'plan.json')
    branches = []
    for branch in plan['branches']:
        cid = branch['case_id']
        if cases and cid not in cases:
            continue
        if cid not in ('dev_ebgp_prefix_01', 'dev_ebgp_prefix_02'):
            raise ValueError('Only the two predeclared BGP dev cases are allowed')
        directory = source/cid
        record = read(directory/'record.json')
        request = read(directory/'request.json')
        response = read(directory/'raw-response.json')
        assert request == branch['payload']
        assert sha(directory/'request.json') == record['request_sha256']
        evaluation=record['evaluation']
        feedback_evidence=None
        if calibration:
            evaluation,feedback_evidence=calibration_feedback(calibration,cid,record)
        if rechecked_feedback:
            evaluation,feedback_evidence=rechecked_tool_feedback(rechecked_feedback,cid,record)
        assert evaluation['status'] == 'fail'
        for name, digest in record['candidate_sha256'].items():
            assert sha(directory/'candidate'/name) == digest
        previous_index=branch.get('repair_index',0)
        if type(previous_index) is not int or not 0<=previous_index<5:
            raise ValueError('Maximum five repairs after initial generation')
        next_index=previous_index+1
        initial=request['messages'][:2]
        payload = deepcopy(request)
        payload['messages'], selection = repair_messages(initial, response, 'A2', evaluation, request, guard)
        if explicit_repair:
            import json
            feedback=json.loads(payload['messages'][-1]['content'])
            feedback['instruction']='The previous complete configuration failed verification. Revise it to fix the listed violations while preserving checks already satisfied and all original intent constraints. Do not repeat the failed configuration. Return the complete corrected configs JSON for every router, not an explanation or a patch.'
            payload['messages'][-1]['content']=json.dumps(feedback,ensure_ascii=False)
            selection=dict(selection,contract='explicit-repair-v2')
            if not guard.measure(payload)['within_budget']:
                raise RuntimeError('Explicit repair feedback exceeds context; no generation')
        if fresh_from_intent:
            import json
            feedback=json.loads(payload['messages'][-1]['content'])
            feedback['instruction']='Generate a fresh complete configuration from the original public intent, topology and base configs. Correct the listed verification violations. Do not invent export restrictions. Define and attach every route-map your configuration references. Preserve interface addresses and every required connection. Return complete configs JSON for all routers.'
            payload['messages']=[*initial,{'role':'user','content':json.dumps(feedback,ensure_ascii=False)}]
            selection=dict(selection,contract='fresh-intent-with-calibrated-errors-v1',candidate_context='omitted; fresh regeneration diagnostic')
            if not guard.measure(payload)['within_budget']:
                raise RuntimeError('Fresh regeneration exceeds context; no generation')
        assert payload['options'] == request['options'] and payload['model'] == request['model']
        branches.append(dict(branch, payload=payload, feedback_selection=selection,
                             source_record=str((directory/'record.json').resolve()),
                             source_record_sha256=sha(directory/'record.json'), feedback_evidence=feedback_evidence, repair_index=next_index))
    assert len(branches) == (len(cases) if cases else 2)
    return branches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--fresh-from-intent',action='store_true',help='Dev diagnostic: omit failed assistant config; retain initial input and real errors')
    parser.add_argument('--rechecked-feedback',type=Path,help='Hash-checked real-tool feedback on the exact saved candidate')
    parser.add_argument('--calibration',type=Path,help='Exact saved-candidate real FRR feedback, version/hash checked')
    parser.add_argument('--explicit-repair', action='store_true', help='Dev-only feedback contract v2; default A2 feedback unchanged')
    parser.add_argument('--case', choices=['dev_ebgp_prefix_01','dev_ebgp_prefix_02'], nargs='+')
    args = parser.parse_args()
    if args.calibration and args.rechecked_feedback:
        parser.error('Choose calibration or rechecked feedback, not both')
    with acquire(ROOT):
        guard = ContextGuard(ROOT)
        branches = prepare(args.source, guard, args.case, args.explicit_repair, args.calibration, args.fresh_from_intent, args.rechecked_feedback)
        settings=source_settings(args.source)
        if args.prepare_only:
            print('Prepared',len(branches),'source-verified A2 repairs; no generation or output created')
            return
        args.out.mkdir(parents=True, exist_ok=False)
        scope='Fresh dev regeneration from initial public intent and real errors; previous assistant omitted; not standard A2 or official evaluation' if args.fresh_from_intent else __doc__
        save(args.out/'plan.json', {'scope': scope, 'source': str(args.source.resolve()),
             'source_plan_sha256': sha(args.source/'plan.json'), 'branches': branches, 'settings':settings, 'repair_budget':5,
             'generation_timeout_seconds': 900, 'feedback_contract': 'fresh-intent-with-calibrated-errors-v1' if args.fresh_from_intent else ('explicit-repair-v2' if args.explicit_repair else 'structured-errors-v1'),
             'source_sha256': {str(p): sha(p) for p in [Path(__file__).resolve(), ROOT/'scripts/dev_remediation_pilot.py', *sorted((ROOT/'src').rglob('*.py'))]}})
        rows = []
        failure = None
        try:
            client = OllamaClient(settings['endpoint'])
            pre = args.out/'model-preflight'
            pre.mkdir()
            pilot.check_model(client, pre)
            require_batfish(ROOT, args.out/'batfish-readiness')
            for branch in branches:
                _, record = generation(branch, branch['payload'], args.out/branch['case_id'], client, guard, timeout=900)
                record['repair_index']=branch['repair_index']
                save(args.out/branch['case_id']/'record.json',record)
                rows.append({'case_id': branch['case_id'], 'repair_index': branch['repair_index'],
                             'status': record['evaluation']['status'], 'gate': record['evaluation'].get('gate'),
                             'tool_statuses': {r['tool']: r['status'] for r in record['evaluation'].get('reports', [])},
                             'metrics': record['metrics'], 'http_seconds': record['http_seconds']})
                save(args.out/'progress.json', rows)
                print(rows[-1], flush=True)
        except Exception as exc:
            failure = f'{type(exc).__name__}: {exc}'
            raise
        finally:
            save(args.out/'summary.json', {'scope': scope, 'planned': len(branches), 'completed_responses': len(rows),
                 'records': rows, 'first_error': failure, 'full_case_acceptance': False})


if __name__ == '__main__':
    main()
