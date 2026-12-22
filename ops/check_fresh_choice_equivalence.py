"""Verifier-only roundtrip of a completed proof; never feeds a model request."""
from copy import deepcopy
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src')]
from a1_intent_routing import bgp_fresh_choice as contract
from a1_intent_routing.bgp_patch_acceptance import sha, ir_hash, verify_snapshot
from a1_intent_routing.bgp_hybrid_eval import load_case
from a1_intent_routing.bgp_public_prefix_requirements import build


def check():
    completed_path = ROOT / 'results/bgp-staged-model-20261207/completed.json'
    completed = json.loads(completed_path.read_text())
    for path, expected in completed['evidence_sha256'].items():
        if sha(path) != expected:
            raise RuntimeError('Historical evidence changed: ' + path)
    checkpoint_path = ROOT / 'runs/bgp-model-full-lab-20261207-01/accepted-parent.json'
    checkpoint = json.loads(checkpoint_path.read_text())
    if checkpoint != completed['accepted_checkpoint']:
        raise RuntimeError('Checkpoint pointer mismatch')
    parent = json.loads(Path(checkpoint['ir']).read_text())
    frame = json.loads(Path(checkpoint['frame']).read_text())
    if ir_hash(parent) != checkpoint['ir_sha256'] or not verify_snapshot(frame):
        raise RuntimeError('Checkpoint identity invalid')
    public, topology, base, _ = load_case(ROOT, 'dev_ebgp_prefix_02')
    prefixes = {p['host']: p['prefix'] for p in build(public, topology)['prefix_requirements']}
    wire = deepcopy(parent)
    wire['version'] = contract.VERSION
    sources = {}
    for host, prefix in prefixes.items():
        owners = [n['id'] for n in parent['devices'] if prefix in n['originate']]
        if len(owners) != 1:
            raise RuntimeError('Historical IR not representable by single-source contract')
        sources[host] = owners[0]
    if any(p not in prefixes.values() for n in parent['devices'] for p in n['originate']):
        raise RuntimeError('Historical IR has origins outside selected contract')
    for node in wire['devices']:
        del node['originate']
    wire['source_router_for_host_lan'] = sources
    restored, configs = contract.materialize(wire, prefixes, base)
    if restored != parent:
        raise RuntimeError('IR roundtrip mismatch')
    directory = Path(checkpoint['ir']).parent / 'configs'
    equal = {node: configs[node].encode() == (directory / (node + '.conf')).read_bytes() for node in configs}
    if not all(equal.values()):
        raise RuntimeError('Native config bytes differ; cannot reuse evidence')
    return {'status': 'exact_roundtrip_verified', 'version': contract.VERSION,
            'scope': 'verifier-only replay, not fresh generation or new model score',
            'checkpoint': str(checkpoint_path), 'checkpoint_sha256': sha(checkpoint_path),
            'ir_sha256': ir_hash(restored), 'configs_byte_equal': equal,
            'historical_evidence_files_verified': len(completed['evidence_sha256']),
            'calls_started': 0, 'lab_deploys': 0,
            'limitations': 'Equivalence for this accepted IR only; not calibration of every new output.'}


if __name__ == '__main__':
    result = check()
    out = ROOT / 'results/fresh-choice-dev-20261207/equivalence.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise RuntimeError('Preserve existing equivalence receipt')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, indent=2))
