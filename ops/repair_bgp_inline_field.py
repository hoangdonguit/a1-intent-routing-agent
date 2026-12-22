"""One field-edit diagnostic, all structural operations remain available."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import repair_bgp_inline_candidate as generic
import probe_bgp_inline as inline
from a1_intent_routing.bgp_inline_compiler_v3 import apply as old_wire_apply, render, COMPILER_VERSION
from a1_intent_routing.bgp_inline_fields import apply, schema, resolved_view, VERSION
from a1_intent_routing.bgp_public_precheck_v3 import audit
from a1_intent_routing.bgp_hybrid_eval import dump
from finish_bgp_7b_pair import CorrectedGuard


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    parser.add_argument('--source', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.action == 'prepare':
        if args.source is None:
            parser.error('--source required')
        generic.apply = old_wire_apply
        generic.resolved_view = resolved_view
        generic.audit = audit
        generic.schema = schema
        generic.prepare(args.source.resolve(), out)
        request = json.loads((out / 'request.json').read_text())
        request['messages'][0]['content'] = (ROOT / 'prompts/bgp-inline-policy-v2.txt').read_text()
        measured = CorrectedGuard().measure(request)
        if not measured['within_budget']:
            raise RuntimeError('Unchanged context/output reserve exceeded')
        dump(out / 'request.json', request)
        dump(out / 'preflight.json', measured)
        plan = json.loads((out / 'plan.json').read_text())
        paths = [Path(__file__).resolve(), ROOT / 'prompts/bgp-inline-policy-v2.txt',
                 ROOT / 'src/a1_intent_routing/bgp_inline_fields.py',
                 ROOT / 'src/a1_intent_routing/bgp_inline_compiler_v3.py',
                 ROOT / 'src/a1_intent_routing/bgp_public_precheck_v3.py']
        plan['files'].update({str(p.relative_to(ROOT)): inline.engine.old.pair.sha(p) for p in paths})
        plan.update(version='bgp-inline-field-diagnostic-v2', wire_contract=VERSION,
                    compiler_version=COMPILER_VERSION, planned_new_model_calls=1,
                    request_hash=inline.engine.old.pair.sha(out / 'request.json'))
        plan.pop('new_model_calls', None)
        dump(out / 'plan.json', plan)
        (out / 'plan.sha256').write_text(inline.engine.old.pair.sha(out / 'plan.json') + '\n')
        print('Field contract prepared;', measured['prompt_tokens'], 'input tokens; max one call.')
    else:
        inline.OUT = out
        inline.apply = apply
        inline.schema = schema
        inline.audit = audit
        inline.engine.OUT = out
        inline.engine.render = render
        inline.engine.checked()
        if args.action == 'check':
            print('Field contract/source/compiler hashes verified.')
        else:
            inline.engine.stage = inline.stage
            try:
                inline.engine.run()
            finally:
                path = out / 'summary.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    result.update(wire_contract=VERSION, compiler_version=COMPILER_VERSION,
                                  raw_wire_schema_valid=(out / 'raw-wire-schema.json').exists())
                    dump(path, result)


if __name__ == '__main__':
    main()
