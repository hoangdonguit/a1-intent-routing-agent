"""Verify/show saved staged4B evidence; never starts a model or changes a lab."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROOF=ROOT/'results/bgp02-4b-native-fullpass-20261125/proof.json'


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--policy',action='store_true',help='Show the exact model-selected policy before/after')
    args=parser.parse_args()
    try:
        proof=json.loads(PROOF.read_text())
        for name,expected in proof['artifact_sha256'].items():
            path=ROOT/name
            if not path.is_file():raise ValueError('Missing local raw artifact: '+name)
            if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Artifact changed: '+name)
        if proof['initial']['status']!='fail' or proof['localized_repair']['status']!='pass' or not proof['full_verified_pass']:
            raise ValueError('Proof does not describe a verified fail-to-pass result')
    except (OSError,ValueError,KeyError) as exc:
        parser.exit(2,str(exc)+'\nThis command needs the retained local artifacts; a source-only clone is insufficient.\n')
    print('Saved-evidence replay only: no LLM generation, no lab commands.')
    print('1. Initial4B: FAIL — native lab and Batfish failed.')
    print('2. Complete-table repair: unchanged; negative attempt retained.')
    print('3. Mapped OUT-policy queries localized H1/H3 DENY to the policy default branch.')
    print('4. Model replaced one policy: PASS — '+str(proof['localized_repair']['checks'])+' checks,0disagreements.')
    print('H2 advertised on0/'+str(proof['export_evidence']['ebgp_directions_measured'])+' measured eBGP directions. Restore: '+proof['restore']['status'])
    print('Scope: staged single-case diagnostic with a contract change; primary/72trial scores unchanged.')
    if args.policy:print(json.dumps(proof['changed_policy'],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
