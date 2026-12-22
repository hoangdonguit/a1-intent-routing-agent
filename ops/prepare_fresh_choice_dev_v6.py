"""Offline preparation of fresh-choice v6: public router-adjacency table in the round-0 input.

No model call, no lab deploy. Additive to v2-v5 (hashes locked by closed runs). Motivation (dev v3-v5,
`docs/CHAN_DOAN_V3.md`): the remaining failures are address look-ups, not syntax. The model must join
topology links with node interfaces to find "the neighbor's address on the shared link"; it picked the
router's own address (eBGP), another router's address (path_01) or a wrong remote ASN. v6 adds a
`router_links` field (src/a1_intent_routing/adjacency_table.py, a pure join of public facts, plus the
public neighbor ASN for eBGP) to the user message of path_regression and ebgp_prefix, and one sentence in
the system prompt telling how to use it. Applied identically to B1/A1/A2; A2 repair feedback is the v4
one (next-hop findings), the v5 path-deviation finding is dropped (no gain, near-answer).
Control is the closed v4 run; both arms here carry identical payloads. Only path and eBGP are generated.
"""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import prepare_fresh_choice_dev_v2 as p2
from a1_intent_routing import adjacency_table
from a1_intent_routing.benchmark import load_public
from a1_intent_routing import fresh_choice_v2 as v2
from finish_bgp_7b_pair import CorrectedGuard

V2_CHECK = p2.check  # captured: the v6 runner replaces p2.check with check() below

VERSION = 'fresh-choice-atomic-prepost-v6'
OUT = ROOT / 'runs/fresh-choice-dev-v6-prep-20261210-01'
BGP_CONTROL, BGP_TREATMENT = v2.BGP_PROMPT, 'bgp-fresh-host-source-v4'
ADJACENCY_GROUPS = ('path_regression', 'ebgp_prefix')
FRR = {  # task group -> system prompt file stem; None keeps the frr-system-v1 default
    'control': {'ospf': 'frr-system-v5-interface-order', 'path_regression': 'frr-system-v7-adjacency', 'static': None},
    'treatment': {'ospf': 'frr-system-v5-interface-order', 'path_regression': 'frr-system-v7-adjacency', 'static': None},
}
BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
ARM_LABELS = {'control': 'identical to treatment (the comparison baseline is the closed v4 run, no router_links)',
              'treatment': 'task-aware-v6: path v7 + bgp v4 prompts, router_links in the user message, v4 A2 next-hop feedback'}
CHANGED_GROUPS = ()
METHODS = p2.METHODS


def request(cid, group, arm):
    version = FRR[arm].get(group)
    base = p2.initial(cid, version, BGP[arm], groups=(group,) if version else ())
    if group not in ADJACENCY_GROUPS:
        return base
    public, _, topology, _ = load_public(ROOT, cid, 'dev')
    asns = public['specification'].get('bgp', {}).get('asns') if group == 'ebgp_prefix' else None
    return adjacency_table.with_adjacency(base, topology, asns)


def my_files():
    paths = [Path(__file__), ROOT / 'ops/run_fresh_choice_dev_v6.py', ROOT / 'ops/run_fresh_choice_dev_v6.sh',
             ROOT / 'src/a1_intent_routing/adjacency_table.py', ROOT / 'ops/run_fresh_choice_dev_v4.py',
             ROOT / 'ops/prepare_fresh_choice_dev_v4.py',
             ROOT / 'src/a1_intent_routing/static_next_hop_feedback.py', ROOT / 'ops/prepare_fresh_choice_dev_v3.py',
             ROOT / 'prompts/frr-system-v6-static-only.txt', ROOT / 'prompts/frr-system-v7-adjacency.txt',
             ROOT / 'prompts/bgp-fresh-host-source-v3.txt', ROOT / 'prompts/bgp-fresh-host-source-v4.txt',
             ROOT / 'prompts/frr-system-v5-interface-order.txt']
    return {str(p.resolve()): p2.sha(p) for p in paths}


def prepare(out):
    if out.exists():
        raise RuntimeError('Preserve existing output; select a new --out')
    entries = p2.dev_entries()
    guard = CorrectedGuard()
    requests = {arm: {e['case_id']: request(e['case_id'], e['task_group'], arm) for e in entries} for arm in FRR}
    contexts = {arm: {cid: guard.measure(r) for cid, r in requests[arm].items()} for arm in FRR}
    if not all(c['within_budget'] for arm in contexts for c in contexts[arm].values()):
        raise RuntimeError('Initial request exceeds pinned context')
    per_case = {}
    for e in entries:
        a, b = (requests[arm][e['case_id']] for arm in ('control', 'treatment'))
        same = p2.only_system_prompt_differs(a, b)
        differs = a != b
        if not same or differs != (e['task_group'] in CHANGED_GROUPS):
            raise RuntimeError('Arms differ beyond the targeted system prompts: ' + e['case_id'])
        per_case[e['case_id']] = {'task_group': e['task_group'], 'system_prompt_differs': differs,
                                  'everything_else_equal': same}
    worst = p2.worst_repair_estimate(guard, None)
    for group, row in worst.items():
        delta = max((contexts['treatment'][e['case_id']]['prompt_tokens'] - contexts['control'][e['case_id']]['prompt_tokens']
                     for e in entries if e['task_group'] == group), default=0)
        need = row['prompt_tokens_v1'] + max(delta, 0) + p2.OPTIONS['num_predict'] + 64
        row['treatment'] = {'extra_prompt_tokens_vs_control': delta, 'required_tokens': need,
                            'num_ctx': p2.OPTIONS['num_ctx'], 'within_budget': need <= p2.OPTIONS['num_ctx']}
    out.mkdir(parents=True)
    for arm in FRR:
        for cid, payload in requests[arm].items():
            p2.save(out / ('initial-' + arm) / (cid + '.json'), payload)
    p2.save(out / 'token-budget.json', {'tokenizer': 'scripts/count_context_qwen25_ollama.py (pinned, local)',
                                        'margin': 64, 'initial_context': contexts,
                                        'worst_saved_repair_payload_per_group': worst})
    saved = dict(p2.ARMS)
    try:
        p2.ARMS.update({'control': FRR['control']['path_regression'], 'treatment': FRR['treatment']['ospf']})  # real file stems for hashing
        files = p2.source_files(entries, BGP_TREATMENT) | my_files()
    finally:
        p2.ARMS.clear(); p2.ARMS.update(saved)
    p2.save(out / 'manifest.json', {
        'version': VERSION, 'kind': 'task-aware-prompt-prep', 'status': 'offline_prepared_not_launched',
        'input_mode': 'structured; not Vietnamese end-to-end',
        'commitment_scope': v2.commitment_scope(p2.MODEL, p2.OPTIONS['num_ctx']),
        'model': p2.MODEL, 'model_digest': p2.DIGEST, 'options': p2.OPTIONS,
        'cases': [e['case_id'] for e in entries], 'methods': list(METHODS), 'planned_repeats': 3,
        'calls_started': 0, 'lab_deploys': 0, 'primary_changed': False, 'grader_changed': False,
        'bgp_prompt': BGP_TREATMENT,
        'ablation': {'variable': 'router_links in the user message and one prompt sentence (path v7, bgp v4) for path_regression and ebgp_prefix',
                     'groups': list(ADJACENCY_GROUPS), 'arms': ARM_LABELS,
                     'prompts': {arm: {'frr': FRR[arm], 'bgp': BGP[arm]} for arm in FRR},
                     'held_constant': ['input_mode', 'model', 'options', 'output schema', 'user message',
                                       'OSPF, path and eBGP payloads', 'eBGP repair (atomic-action) prompt'],
                     'per_case': per_case},
        'diagnosis': 'docs/CHAN_DOAN_V3.md (v5/v6 sections)',
        'selection_rule': 'dev only; no version selection by the 24 evaluation cases; freeze before any evaluation',
        'readiness': {'initial_context': True, 'operational_health': False,
                      'controller_integration': False, 'new_method_calibration': False},
        'initial_sha256': {arm: {cid: p2.sha(out / ('initial-' + arm) / (cid + '.json')) for cid in requests[arm]}
                           for arm in FRR},
        'parent_campaign': {'id': p2.V1_CAMPAIGN.name,
                            'manifest_sha256': (p2.V1_CAMPAIGN / 'manifest.sha256').read_text().strip(),
                            'note': 'read-only reference; closed and not modified'},
        'limitations': ['not comparable with primary (4B, context 8192, v1 prompt, num_predict 2048)',
                        'control: closed v4 run (`runs/fresh-choice-dev-v4-20261209-01`, path 9/18) and v3 (eBGP 0/18); B1/A1 rerun re-tests determinism',
                        'router_links is a changed input contract for path and eBGP; for eBGP it also carries the public neighbor ASN, a strong assist that resolves peer/remote-as facts: report it as such',
                        'router_links joins public facts; it does not name which neighbor a route needs',
                        'static, OSPF are not rerun in v6 and keep the v1/v5 prompts without router_links; a final method with router_links for every group still needs their regression check',
                        'eBGP repair rounds still use the locked atomic-action prompt, which does not see router_links beyond what the saved payload carries',
                        'designed after dev diagnosis of 2 cases per group: do not generalise from dev results'],
        'files': files})
    (out / 'manifest.sha256').write_text(p2.sha(out / 'manifest.json') + '\n')
    print(json.dumps({'status': 'prepared_offline', 'calls_started': 0, 'lab_deploys': 0,
                      'manifest': str(out / 'manifest.json')}))


def check(out):
    value = json.loads((out / 'manifest.json').read_text())
    saved = dict(p2.ARMS)
    try:
        p2.ARMS.update({'control': FRR['control']['path_regression'], 'treatment': FRR['treatment']['ospf']})
        V2_CHECK(out)  # manifest/source/payload hashes and system-prompt-only difference
    finally:
        p2.ARMS.clear(); p2.ARMS.update(saved)
    if value['version'] != VERSION:
        raise RuntimeError('Not a v6 preparation')
    print('v6 prep hashes verified; zero generation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    (prepare if args.action == 'prepare' else check)(args.out.resolve())
