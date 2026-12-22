"""Offline preflight only: eight public requests; no model call or lab deploy."""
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
from a1_intent_routing.benchmark import load_public, model_request
from a1_intent_routing.bgp_public_prefix_requirements import build
from finish_bgp_7b_pair import CorrectedGuard

OUT = ROOT / 'runs/fresh-choice-dev-preflight-20261207-01'
OPTIONS = dict(num_ctx=12288, num_predict=4096, temperature=0, seed=539,
               top_k=40, top_p=0.9, repeat_penalty=1.0)
MODEL = 'qwen2.5:7b-instruct-q4_K_M'
DIGEST = '845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def initial(cid):
    settings = json.loads((ROOT / 'configs/experiment-v2.json').read_text())
    settings['model']['tag'] = MODEL
    settings['options'] = deepcopy(OPTIONS)
    public, topology, request = model_request(ROOT, cid, 'dev', 'structured', settings)
    request.update(model=MODEL, options=deepcopy(OPTIONS), think=False, keep_alive='30m')
    if public['task_group'] == 'ebgp_prefix':
        _, _, _, base = load_public(ROOT, cid, 'dev')
        view = build(public, topology)
        request['messages'][0]['content'] = (ROOT / 'prompts/bgp-fresh-host-source-v1.txt').read_text()
        request['messages'][1]['content'] = json.dumps({
            'specification': public['specification'], 'topology': asdict(topology),
            'base_configs': base, 'public_prefix_requirements': view,
        }, ensure_ascii=False, separators=(',', ':'))
        request['format'] = contract.schema(base, [r['host'] for r in view['prefix_requirements']])
    return request


def prepare(out):
    if out.exists():
        raise RuntimeError('Preserve existing output; select a new --out')
    entries = json.loads((ROOT / 'data/benchmark/manifest.json').read_text())['entries']
    entries = [e for e in entries if e['split'] == 'dev']
    if len(entries) != 8:
        raise RuntimeError('Expected exactly eight dev cases')
    requests = {e['case_id']: initial(e['case_id']) for e in entries}
    guard = CorrectedGuard()
    contexts = {cid: guard.measure(payload) for cid, payload in requests.items()}
    if not all(c['within_budget'] for c in contexts.values()):
        raise RuntimeError('At least one initial request exceeds pinned context')
    out.mkdir(parents=True)
    for cid, payload in requests.items():
        save(out / 'initial' / (cid + '.json'), payload)
    sources = [Path(__file__), ROOT / 'src/a1_intent_routing/bgp_fresh_choice.py',
               ROOT / 'prompts/bgp-fresh-host-source-v1.txt',
               ROOT / 'src/a1_intent_routing/bgp_public_prefix_requirements.py',
               ROOT / 'src/a1_intent_routing/bgp_inline_compiler_v3.py',
               ROOT / 'src/a1_intent_routing/bgp_plan.py',
               ROOT / 'src/a1_intent_routing/benchmark.py',
               ROOT / 'src/a1_intent_routing/one_pass.py',
               ROOT / 'ops/finish_bgp_7b_pair.py',
               ROOT / 'scripts/count_context_qwen25_ollama.py',
               ROOT / 'data/benchmark/manifest.json', ROOT / 'configs/experiment-v2.json']
    for entry in entries:
        directory = ROOT / entry['path']
        public = json.loads((directory / 'public.json').read_text())
        sources += [directory / 'public.json', (directory / public['topology']).resolve()]
        sources += list((directory / 'base').glob('*.conf'))
    save(out / 'manifest.json', {
        'version': contract.VERSION, 'status': 'initial_payload_preflight_only',
        'input_mode': 'structured; not Vietnamese end-to-end',
        'cases': [e['case_id'] for e in entries], 'model': MODEL, 'model_digest': DIGEST,
        'options': OPTIONS, 'methods': ['B1', 'A1', 'A2'],
        'fairness': 'one shared initial payload per case, reused byte-for-byte by each method',
        'planned_repeats': 3, 'planned_trajectories': 72, 'planned_max_calls': 312,
        'calls_started': 0, 'lab_deploys': 0, 'primary_changed': False,
        'readiness': {'initial_context': True, 'operational_health': False,
                      'controller_integration': False, 'new_method_calibration': False},
        'initial_context': contexts,
        'initial_sha256': {cid: sha(out / 'initial' / (cid + '.json')) for cid in requests},
        'files': {str(p.resolve()): sha(p) for p in sorted(set(sources))},
        'limitations': ['single source per advertised host LAN only',
                       'schema validity is not FRR/network validity',
                       'preflight is not a frozen or launched campaign'],
    })
    (out / 'manifest.sha256').write_text(sha(out / 'manifest.json') + '\n')
    print(json.dumps({'status': 'preflight_complete', 'requests': len(requests),
                      'calls_started': 0, 'summary': str(out / 'manifest.json')}))


def check(out):
    manifest = out / 'manifest.json'
    if sha(manifest) != (out / 'manifest.sha256').read_text().strip():
        raise RuntimeError('Manifest drift')
    value = json.loads(manifest.read_text())
    for path, expected in value['files'].items():
        if sha(path) != expected:
            raise RuntimeError('Source/input drift: ' + path)
    for cid, expected in value['initial_sha256'].items():
        if sha(out / 'initial' / (cid + '.json')) != expected:
            raise RuntimeError('Payload drift: ' + cid)
    print('Eight public initial payload hashes verified; zero generation; campaign not ready.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'check'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    (prepare if args.action == 'prepare' else check)(args.out.resolve())
