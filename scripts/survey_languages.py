"""Four equivalent dev VI/EN pairs, single generation each; never official eval."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from dev_remediation_pilot import ROOT, SETTINGS, generation, save, sha
from a1_intent_routing.benchmark import model_request, select_prompt
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.ollama_client import OllamaClient
from a1_intent_routing.run_lock import acquire

EN = {
    'dev_static_01': 'Require connectivity from H1 (192.168.1.10) to H2 (192.168.2.10); every available forwarding path must follow exactly H1 → R1 → R2 → H2. Require connectivity from H2 (192.168.2.10) to H1 (192.168.1.10); every available forwarding path must follow exactly H2 → R2 → R1 → H1. Use static routing only; preserve interface addresses and host gateways, and modify routing only.',
    'dev_ospf_01': 'Require connectivity from H1 (192.168.1.10) to H2 (192.168.2.10); every available forwarding path must follow exactly H1 → R1 → R2 → H2. Require connectivity from H2 (192.168.2.10) to H1 (192.168.1.10); every available forwarding path must follow exactly H2 → R2 → R1 → H1. Use OSPF only; preserve interface addresses and host gateways, and modify routing only. Use OSPF area 0.0.0.0, advertise all LANs, make host-facing interfaces passive, and learn remote LANs through OSPF. The original operator requires cost 10 on every interface.',
    'dev_ebgp_prefix_01': 'Require connectivity from H1 (192.168.1.10) to H2 (192.168.2.10). Require connectivity from H2 (192.168.2.10) to H1 (192.168.1.10). Use BGP only; preserve interface addresses and host gateways, and modify routing only. Establish IPv4 eBGP sessions at both ends of every router-to-router link with different ASNs in the topology, using the separately supplied fixed ASNs; advertise the H1/H2/H3 LANs. All other routers must learn permitted LANs through BGP; prefixes forbidden for export must not be learned through BGP.',
    'dev_path_regression_01': 'Require connectivity from H1 (192.168.1.10) to H2 (192.168.2.10); every available forwarding path must follow exactly H1 → R1 → R2 → H2. Require connectivity from H2 (192.168.2.10) to H1 (192.168.1.10); every available forwarding path must follow exactly H2 → R2 → R1 → H1. Preserve existing connectivity from H3 (192.168.3.10) to H2 (192.168.2.10); every available forwarding path must follow exactly H3 → R3 → R2 → H2. Preserve existing connectivity from H2 (192.168.2.10) to H3 (192.168.3.10); every available forwarding path must follow exactly H2 → R2 → R3 → H3. Use static routing only; preserve interface addresses and host gateways, and modify routing only.',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare', 'run'])
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--plan', type=Path)
    args = p.parse_args()
    with acquire(ROOT):
        args.out.mkdir(parents=True, exist_ok=False)
        if args.action == 'prepare':
            prompt, _, _ = select_prompt(ROOT)
            branches = []
            for cid, english in EN.items():
                public, topology, request = model_request(ROOT, cid, 'dev', 'vietnamese', SETTINGS, system_prompt=prompt)
                vi = json.loads(request['messages'][1]['content'])
                en = deepcopy(vi)
                en['intent'] = english
                for language, payload in [('vi', vi), ('en', en)]:
                    candidate = deepcopy(request)
                    candidate['messages'][1]['content'] = json.dumps(payload, ensure_ascii=False)
                    branches.append({'case_id': cid, 'language': language,
                                     'routers': [n.name for n in topology.nodes if n.kind == 'router'], 'request': candidate})
            sources = [*sorted((ROOT/'src').rglob('*.py')), ROOT/'scripts/dev_remediation_pilot.py', Path(__file__).resolve(), ROOT/'prompts/frr-system-v1.txt']
            save(args.out/'plan.json', {'version': 'vi-en-dev-v1', 'official_benchmark': False,
                 'scope': '4 pairs, 1 repeat, one-pass, no repair; syntax/Batfish only until lab replay',
                 'translation_review': 'manual semantic translation of public intent; identical topology/base/fixed ASN; no structured replacement or oracle',
                 'branches': branches, 'sha256': {str(p): sha(p) for p in sources}})
            return
        if not args.plan:
            p.error('--plan required')
        plan = json.loads(args.plan.read_text())
        if any(sha(path) != h for path, h in plan['sha256'].items()):
            raise RuntimeError('Frozen code/prompt changed')
        save(args.out/'plan.json', plan)
        client, guard = OllamaClient(SETTINGS['endpoint']), ContextGuard(ROOT)
        tags, _ = client.request('/api/tags')
        if not any(m.get('digest') == SETTINGS['model']['digest'] for m in tags['models']):
            raise RuntimeError('Pinned model digest missing')
        save(args.out/'model-inventory.json', tags)
        rows = []
        try:
            for branch in plan['branches']:
                directory = args.out/(branch['case_id']+'-'+branch['language'])
                response, record = generation(branch, branch['request'], directory, client, guard)
                rows.append({'case_id': branch['case_id'], 'language': branch['language'],
                             'status': record['evaluation']['status'], 'metrics': record['metrics'],
                             'tool_seconds': record['tool_seconds'], 'total_seconds': record['total_seconds'],
                             'record': str((directory/'record.json').resolve())})
                save(args.out/'progress.json', rows)
                print(branch['case_id'], branch['language'], rows[-1]['status'], flush=True)
        finally:
            save(args.out/'summary.json', {'version': plan['version'], 'scope': plan['scope'],
                 'records': rows, 'completed_calls': len(rows), 'planned_calls': 8,
                 'conclusion': 'small descriptive dev survey; no causal or population-level language claim; no full pass without lab'})


if __name__ == '__main__':
    main()
