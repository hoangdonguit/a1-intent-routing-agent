"""Reproduce the saved export failure without Ollama, Docker, sudo or lab."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.bgp_actions import apply
from a1_intent_routing.bgp_action_guard import stage, RejectedTransaction
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_plan import unique_json, semantic_digest


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--run', type=Path, default=ROOT / 'runs/bgp-export-witness-20261122-01')
    args = parser.parse_args()
    plan = json.loads((args.run / 'plan.json').read_text())
    actions = json.loads((args.run / 'actions.json').read_text())
    raw = json.loads((args.run / 'raw-response.json').read_text())
    if unique_json(raw['message']['content']) != actions:
        raise RuntimeError('Saved actions differ from raw model output')
    candidate = apply(plan['parent'], actions)
    public, topology, _, _ = load_case(ROOT, plan['case_id'])
    try:
        stage(plan['parent'], actions, public, topology)
    except RejectedTransaction as exc:
        report = exc.report
    else:
        raise RuntimeError('Expected recorded transaction rejection did not reproduce')
    saved = json.loads((args.run / 'guard.json').read_text())
    if saved != report:
        raise RuntimeError('Reproduced public report differs from saved evidence')
    peers = [p for d in candidate['devices'] for p in d['peers'] if p['ipv4']]
    print(json.dumps({'case_id': plan['case_id'], 'candidate_hash': semantic_digest(candidate),
        'active_bindings': len(peers), 'unattached_exports': sum(p['export'] == 'none' for p in peers),
        'public_failures': [e['property'] for e in report['errors']],
        'model_calls': 0, 'lab_mutations': 0, 'full_verified_pass': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
