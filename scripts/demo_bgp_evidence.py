"""Replay hash-checked BGP model repair evidence; no model or lab commands."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path


def verified_proof(path):
    proof=json.loads(path.read_text())
    if proof.get('proof_type')!='linked-dev-bgp-model-repair-v1':
        raise ValueError('Unsupported proof format')
    for name,digest in proof['evidence_sha256'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Evidence hash mismatch: '+name)
    initial=json.loads(Path(proof['initial_record']).read_text())
    full=json.loads(Path(proof['full_evaluation']).read_text())
    tools={r['tool']:r['status'] for r in full['reports']}
    if initial['evaluation']['status']!='fail' or full['status']!='pass' or full.get('disagreements'):
        raise ValueError('Not an observed fail-to-full-pass chain')
    if not all(tools.get(t)=='pass' for t in ('syntax_checker','protocol_scope','batfish_verifier','lab_ping_tester')):
        raise ValueError('Missing required tool pass')
    return proof


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof',type=Path,default=Path('results/bgp-context-repair-20261117/repair-demo.json'))
    parser.add_argument('--router',default='R1');args=parser.parse_args()
    proof=verified_proof(args.proof)
    print('SAVED EVIDENCE REPLAY: one observed dev case, not a new/live generation or full benchmark.')
    print(proof['case_id'],'syntax fail -> real FRR feedback -> model repair -> full lab/Batfish pass')
    print('tools:',proof['tools'])
    print('input tokens:',proof['input_tokens'],'output tokens:',proof['output_tokens'],'generation HTTP seconds:',round(proof['generation_http_seconds'],2))
    print('feedback request:',proof['feedback_request']);print('full evaluation:',proof['full_evaluation'])
    routers={p.stem for p in Path(proof['repaired_configs']).glob('*.conf')}
    if args.router not in routers:raise ValueError('Unknown router')
    old=(Path(proof['initial_configs'])/(args.router+'.conf')).read_text().splitlines(keepends=True)
    new=(Path(proof['repaired_configs'])/(args.router+'.conf')).read_text().splitlines(keepends=True)
    print(''.join(difflib.unified_diff(old,new,fromfile=args.router+' initial model config',tofile=args.router+' repaired model config')))


if __name__=='__main__':main()
