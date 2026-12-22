"""One rule-granularity A2 diagnostic using existing native failure evidence."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import repair_bgp_import as previous
from a1_intent_routing.bgp_rule_edit import apply, schema, VERSION
from a1_intent_routing.bgp_inline_compiler_v3 import render, COMPILER_VERSION
from a1_intent_routing.bgp_public_precheck_v3 import audit
from a1_intent_routing.bgp_hybrid_eval import dump
from finish_bgp_7b_pair import CorrectedGuard

OUT = ROOT / 'runs/bgp-rule-repair-20261124-01'


def prepare():
    previous.OUT = OUT
    previous.prepare()
    request = json.loads((OUT / 'request.json').read_text())
    request['messages'][0]['content'] = (ROOT / 'prompts/bgp-inline-policy-v3.txt').read_text()
    plan = json.loads((OUT / 'plan.json').read_text())
    request['format'] = schema({d['id'] for d in plan['parent']['devices']})
    context = CorrectedGuard().measure(request)
    if not context['within_budget']:
        raise RuntimeError('Unchanged context/output reserve exceeded')
    dump(OUT / 'request.json', request)
    dump(OUT / 'preflight.json', context)
    files = [Path(__file__).resolve(), ROOT / 'ops/repair_bgp_import.py',
             ROOT / 'src/a1_intent_routing/bgp_rule_edit.py', ROOT / 'prompts/bgp-inline-policy-v3.txt']
    plan['files'].update({str(p.relative_to(ROOT)): previous.inline.engine.old.pair.sha(p) for p in files})
    plan.update(version='bgp-peer-rule-repair-diagnostic-v1', wire_contract=VERSION,
                compiler_version=COMPILER_VERSION,
                scope='one native-backed 7B A2 rule-edit diagnostic; new contract, not comparative benchmark',
                planned_new_model_calls=1, max_calls=1,
                request_hash=previous.inline.engine.old.pair.sha(OUT / 'request.json'))
    dump(OUT / 'plan.json', plan)
    (OUT / 'plan.sha256').write_text(previous.inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
    print('Rule-edit prepared;', context['prompt_tokens'], 'input tokens; maximum one call.')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        inline = previous.inline
        inline.OUT = OUT
        inline.apply = apply
        inline.schema = schema
        inline.audit = audit
        inline.engine.OUT = OUT
        inline.engine.render = render
        inline.engine.checked()
        if args.action == 'check':
            print('Rule contract/native evidence/source hashes verified.')
        else:
            inline.engine.stage = inline.stage
            try:
                inline.engine.run()
            finally:
                path = OUT / 'summary.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    result.update(wire_contract=VERSION, compiler_version=COMPILER_VERSION,
                                  raw_wire_schema_valid=(OUT / 'raw-wire-schema.json').exists())
                    dump(path, result)


if __name__ == '__main__':
    main()
