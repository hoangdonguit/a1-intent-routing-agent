"""One additional origin witness diagnostic, no retry of prior no-op calls."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import adapt_bgp_prefix as engine
from a1_intent_routing.bgp_origin_witness import build_witness
from a1_intent_routing.bgp_hybrid_eval import load_case, dump
from finish_bgp_7b_pair import CorrectedGuard

OLD = engine.OUT
OUT = ROOT / 'runs/bgp-origin-witness-20261124-01'


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run'])
    args = parser.parse_args()
    if args.action == 'prepare':
        engine.engine.inline.engine.OUT = OLD
        plan = engine.engine.inline.engine.checked()
        result_path = Path(plan['parent_lab_result'])
        result = json.loads(result_path.read_text())
        public, topology, _, _ = load_case(ROOT, plan['case_id'])
        body = build_witness(plan['parent'], topology, result)
        request = json.loads((OLD / 'request.json').read_text())
        content = json.loads(request['messages'][1]['content'])
        content['coverage_advisory'] = body
        request['messages'][1]['content'] = json.dumps(content, ensure_ascii=False, separators=(',', ':'))
        request['messages'][0]['content'] += ('\nPreserve the public behavior, not necessarily every original statement. '
            'Evaluate the supplied native route and alternate declared-origin evidence when choosing an equivalent configuration. '
            'A remove followed by add of the same prefix is a no-op and leaves the coverage limitation unchanged.')
        context = CorrectedGuard().measure(request)
        if not context['within_budget']:
            raise RuntimeError('Unchanged context exceeded')
        OUT.mkdir()
        dump(OUT / 'request.json', request); dump(OUT / 'preflight.json', context)
        dump(OUT / 'advisory.json', body)
        files = dict(plan['files'])
        for p in [Path(__file__).resolve(), ROOT / 'src/a1_intent_routing/bgp_origin_witness.py', OLD / 'summary.json', OLD / 'plan.json']:
            files[str(p.relative_to(ROOT))] = engine.engine.inline.engine.old.pair.sha(p)
        plan.update(version='bgp-origin-witness-diagnostic-v1', max_calls=1, files=files,
                    request_hash=engine.engine.inline.engine.old.pair.sha(OUT / 'request.json'))
        dump(OUT / 'plan.json', plan)
        (OUT / 'plan.sha256').write_text(engine.engine.inline.engine.old.pair.sha(OUT / 'plan.json') + '\n')
        print('One witness diagnostic prepared;', context['prompt_tokens'], 'input tokens.')
    else:
        engine.OUT = OUT
        sys.argv = [sys.argv[0], args.action]
        engine.main()


if __name__ == '__main__':
    main()
