"""Offline preparation of fresh-choice v2 and the OSPF/path prompt ablation.

No model call and no lab deploy. The only varying factor is the system prompt
of the ablated task groups (default OSPF and path_regression): control uses
frr-system-v1, treatment uses frr-system-v4-explicit-policy. Input mode, model,
options, output schema and user message are byte-identical between arms. The
eBGP prompt is the single v2 binding prompt in both arms. Closed v1 artifacts
are only read.
"""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
from a1_intent_routing import bgp_fresh_choice as contract
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing.benchmark import load_public, model_request, select_prompt
from a1_intent_routing.bgp_public_prefix_requirements import build
from finish_bgp_7b_pair import CorrectedGuard
import prepare_fresh_choice_dev as v1  # constants only; v1 module stays untouched

OUT = ROOT / 'runs/fresh-choice-dev-v2-prep-20261208-01'
V1_CAMPAIGN = ROOT / 'runs/fresh-choice-dev-20261207-01'
MODEL, DIGEST, OPTIONS = v1.MODEL, v1.DIGEST, v1.OPTIONS
ARMS = {'control': 'frr-system-v1', 'treatment': 'frr-system-v4-explicit-policy'}
GROUPS = ('ospf', 'path_regression')
METHODS = ('B1', 'A1', 'A2')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def dev_entries():
    entries = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
    entries = [e for e in entries if e['split'] == 'dev']
    if len(entries) != 8:
        raise RuntimeError('Expected exactly eight dev cases')
    return entries


def bgp_prompt_text(version):
    path = ROOT / 'prompts' / (version + '.txt')
    return path.read_text(), {'version': version, 'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}


def frr_prompt_text(version):
    """Cataloged variant (hash-verified) or an uncataloged prompts/<version>.txt, hashed in the manifest."""
    catalog = json.loads((ROOT / 'prompts/variants.json').read_text())['variants']
    if version in catalog:
        return select_prompt(ROOT, version)[0]
    return (ROOT / 'prompts' / (version + '.txt')).read_text()


def initial(cid, frr_version, bgp_version=v2.BGP_PROMPT, groups=GROUPS):
    """Public structured request; same builder and options as the v1 campaign."""
    settings = json.loads((ROOT / 'configs/experiment-v2.json').read_text())
    settings['model']['tag'] = MODEL
    settings['options'] = deepcopy(OPTIONS)
    public, topology, request = model_request(ROOT, cid, 'dev', 'structured', settings)
    request.update(model=MODEL, options=deepcopy(OPTIONS), think=False, keep_alive='30m')
    group = public['task_group']
    if group == 'ebgp_prefix':
        _, _, _, base = load_public(ROOT, cid, 'dev')
        view = build(public, topology)
        request['messages'][0]['content'] = bgp_prompt_text(bgp_version)[0]
        request['messages'][1]['content'] = json.dumps({
            'specification': public['specification'], 'topology': asdict(topology),
            'base_configs': base, 'public_prefix_requirements': view,
        }, ensure_ascii=False, separators=(',', ':'))
        request['format'] = contract.schema(base, [r['host'] for r in view['prefix_requirements']])
    elif group in groups:
        request['messages'][0]['content'] = frr_prompt_text(frr_version)
    return request


def only_system_prompt_differs(a, b):
    a, b = deepcopy(a), deepcopy(b)
    a['messages'][0]['content'] = b['messages'][0]['content'] = ''
    return a == b


def source_files(entries, bgp_version=v2.BGP_PROMPT):
    paths = [Path(__file__), ROOT / 'ops/run_fresh_choice_dev_v2.py',
             ROOT / 'ops/replay_fresh_choice_v2_offline.py', ROOT / 'ops/run_fresh_choice_dev_v2.sh', ROOT / 'ops/prepare_fresh_choice_dev.py',
             ROOT / 'ops/finish_bgp_7b_pair.py', ROOT / 'scripts/count_context_qwen25_ollama.py',
             ROOT / 'prompts/variants.json', ROOT / 'prompts/bgp-fresh-host-source-v1.txt',
             ROOT / 'prompts/bgp-fresh-host-source-v2.txt', ROOT / 'prompts' / (bgp_version + '.txt'),
             ROOT / 'configs/experiment-v2.json',
             ROOT / 'data/benchmark/manifest.json']
    paths += [ROOT / 'prompts' / (version + '.txt') for version in ARMS.values()]
    paths += [ROOT / 'src/a1_intent_routing' / name for name in (
        'fresh_choice_v2.py', 'bgp_fresh_choice.py', 'fresh_choice_controller.py', 'bgp_plan.py',
        'benchmark.py', 'one_pass.py', 'bgp_public_prefix_requirements.py', 'bgp_inline_compiler_v3.py')]
    for entry in entries:
        directory = ROOT / entry['path']
        public = json.loads((directory / 'public.json').read_text())
        paths += [directory / 'public.json', (directory / public['topology']).resolve()]
        paths += list((directory / 'base').glob('*.conf'))
    return {str(p.resolve()): sha(p) for p in sorted(set(paths))}


def worst_repair_estimate(guard, groups_seen):
    """Longest saved v1 repair payload per task group, re-measured with the pinned tokenizer."""
    best = {}
    for path in (V1_CAMPAIGN / 'trials').glob('*/round-[1-5]/payload.json'):
        group = next((g for g in ('ebgp_prefix', 'ospf', 'path_regression', 'static')
                      if path.parts[-3].startswith('dev_' + g)), None)
        size = path.stat().st_size
        if group and size > best.get(group, (0, None))[0]:
            best[group] = (size, path)
    result = {}
    for group, (size, path) in sorted(best.items()):
        measured = guard.measure(json.loads(path.read_text()))
        result[group] = {'source': str(path.relative_to(ROOT)), 'bytes': size,
                         'prompt_tokens_v1': measured['prompt_tokens']}
    return result


def prepare(out, bgp_version=v2.BGP_PROMPT):
    if out.exists():
        raise RuntimeError('Preserve existing output; select a new --out')
    entries = dev_entries()
    guard = CorrectedGuard()
    arms, contexts, requests = {}, {}, {}
    for arm, frr_version in ARMS.items():
        requests[arm] = {e['case_id']: initial(e['case_id'], frr_version, bgp_version) for e in entries}
        contexts[arm] = {cid: guard.measure(p) for cid, p in requests[arm].items()}
        if not all(c['within_budget'] for c in contexts[arm].values()):
            raise RuntimeError('Initial request exceeds pinned context: ' + arm)
    ablated = {}
    for entry in entries:
        cid, group = entry['case_id'], entry['task_group']
        same = only_system_prompt_differs(requests['control'][cid], requests['treatment'][cid])
        differs = requests['control'][cid] != requests['treatment'][cid]
        if not same or differs != (group in GROUPS):
            raise RuntimeError('Ablation changed more than the targeted system prompt: ' + cid)
        ablated[cid] = {'task_group': group, 'system_prompt_differs': differs,
                        'everything_else_equal': same}
    worst = worst_repair_estimate(guard, None)
    for arm in ARMS:
        delta = {cid: contexts[arm][cid]['prompt_tokens'] - contexts['control'][cid]['prompt_tokens']
                 for cid in contexts[arm]}
        for group, row in worst.items():
            arm_delta = max((d for cid, d in delta.items()
                             if next(e['task_group'] for e in entries if e['case_id'] == cid) == group), default=0)
            need = row['prompt_tokens_v1'] + arm_delta + OPTIONS['num_predict'] + 64
            row[arm] = {'extra_prompt_tokens_vs_control': arm_delta, 'required_tokens': need,
                        'num_ctx': OPTIONS['num_ctx'], 'within_budget': need <= OPTIONS['num_ctx']}
    out.mkdir(parents=True)
    for arm in ARMS:
        for cid, payload in requests[arm].items():
            save(out / ('initial-' + arm) / (cid + '.json'), payload)
    save(out / 'token-budget.json', {
        'tokenizer': 'scripts/count_context_qwen25_ollama.py (pinned, local)', 'margin': 64,
        'initial_context': contexts, 'worst_saved_repair_payload_per_group': worst,
        'note': 'worst-case estimate re-measures the longest saved v1 repair payload per group and adds the arm prompt delta'})
    prompts = {version: {'path': 'prompts/' + version + '.txt',
                         'sha256': sha(ROOT / 'prompts' / (version + '.txt'))} for version in ARMS.values()}
    bgp = {v: bgp_prompt_text(v)[1] for v in sorted({'bgp-fresh-host-source-v1', v2.BGP_PROMPT, bgp_version})}
    save(out / 'manifest.json', {
        'version': v2.VERSION, 'kind': 'prompt-ablation-prep',
        'status': 'offline_prepared_not_launched',
        'input_mode': 'structured; not Vietnamese end-to-end',
        'commitment_scope': v2.commitment_scope(MODEL, OPTIONS['num_ctx']),
        'model': MODEL, 'model_digest': DIGEST, 'options': OPTIONS,
        'cases': [e['case_id'] for e in entries], 'methods': list(METHODS),
        'planned_repeats': 3, 'planned_trajectories': 72, 'planned_max_calls': 312,
        'calls_started': 0, 'lab_deploys': 0, 'primary_changed': False, 'grader_changed': False,
        'bgp_prompt': bgp_version,
        'ablation': {'variable': 'system prompt of ablated task groups only',
                     'groups': list(GROUPS), 'arms': ARMS,
                     'held_constant': ['input_mode', 'model', 'options', 'output schema', 'user message',
                                       'eBGP prompt (v2 binding prompt in both arms)', 'static payloads'],
                     'per_case': ablated, 'frr_prompts': prompts, 'bgp_prompts': bgp},
        'repair_guard': 'stop stagnated, without model call, when the repair request messages_sha256 '
                        'already occurred in the same trajectory; same rule for A1 and A2',
        'a2_detail': 'undefined policy IDs and declared IDs on undefined-binding rejection; A1 literal FAIL only',
        'parent_campaign': {'id': V1_CAMPAIGN.name, 'manifest_sha256': (V1_CAMPAIGN / 'manifest.sha256').read_text().strip(),
                            'note': 'read-only reference; closed and not modified'},
        'selection_rule': 'dev only; no version selection by the 24 evaluation cases; freeze before any evaluation',
        'readiness': {'initial_context': True, 'operational_health': False,
                      'controller_integration': False, 'new_method_calibration': False},
        'initial_sha256': {arm: {cid: sha(out / ('initial-' + arm) / (cid + '.json')) for cid in requests[arm]}
                           for arm in ARMS},
        'limitations': ['not comparable with primary (4B, context 8192, v1 prompt, num_predict 2048)',
                        'a prompt that changes OSPF/path output is a different method version, not v1',
                        'replay of saved outputs checks the codec only, not model behaviour',
                        'single source per advertised host LAN only; schema validity is not FRR/network validity'],
        'files': source_files(entries, bgp_version),
    })
    (out / 'manifest.sha256').write_text(sha(out / 'manifest.json') + '\n')
    print(json.dumps({'status': 'prepared_offline', 'calls_started': 0, 'lab_deploys': 0,
                      'manifest': str(out / 'manifest.json')}))


def check(out):
    manifest = out / 'manifest.json'
    if sha(manifest) != (out / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Manifest drift')
    value = json.loads(manifest.read_text())
    for path, expected in value['files'].items():
        if sha(path) != expected:
            raise RuntimeError('Source/input drift: ' + path)
    for arm, hashes in value['initial_sha256'].items():
        for cid, expected in hashes.items():
            if sha(out / ('initial-' + arm) / (cid + '.json')) != expected:
                raise RuntimeError('Payload drift: ' + arm + '/' + cid)
    for cid in value['cases']:
        a, b = (json.loads((out / ('initial-' + arm) / (cid + '.json')).read_text()) for arm in ARMS)
        if not only_system_prompt_differs(a, b):
            raise RuntimeError('Ablation differs beyond the system prompt: ' + cid)
    if (V1_CAMPAIGN / 'manifest.sha256').read_text().strip() != value['parent_campaign']['manifest_sha256']:
        raise RuntimeError('Closed v1 campaign manifest changed')
    print('v2 prep hashes verified; ablation differs only in system prompt; zero generation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check'])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--bgp-prompt', default=v2.BGP_PROMPT, help='eBGP system prompt version in prompts/<version>.txt')
    parser.add_argument('--control-prompt', default=ARMS['control'], help='OSPF/path system prompt for the control arm')
    parser.add_argument('--treatment-prompt', default=ARMS['treatment'], help='OSPF/path system prompt for the treatment arm')
    args = parser.parse_args()
    ARMS.update(control=args.control_prompt, treatment=args.treatment_prompt)
    if args.action == 'prepare':
        prepare(args.out.resolve(), args.bgp_prompt)
    else:
        check(args.out.resolve())
