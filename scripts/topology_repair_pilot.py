"""Frozen BGP02 A2 one-repair topology view diagnostic; at most two calls."""
import argparse
import json
from copy import deepcopy
import sys
from pathlib import Path
from saved_candidate_repair import (ROOT, SETTINGS, ContextGuard, acquire, check_other_runners,
    code_hashes, protected_hashes, make_pair, read, save, run, v)
from a1_intent_routing.topology_view import router_endpoint_view

PRIOR = ROOT/'runs/dev-one-repair-feedback-01/dev_ebgp_prefix_02-A2/generation/round-0/request.json'


def branches(guard):
    control = make_pair('dev_ebgp_prefix_02', 1, 'daemon_load', guard)[1]
    assert control['payload'] == read(PRIOR), 'Control differs from previous actual A2 input'
    control['label'] = 'control'
    treatment = deepcopy(control)
    treatment['label'] = 'treatment'
    public = json.loads(treatment['payload']['messages'][1]['content'])
    public['topology'] = router_endpoint_view(public['topology'])
    treatment['payload']['messages'][1]['content'] = json.dumps(public, ensure_ascii=False, separators=(',', ':'))
    treatment['context_preflight'] = guard.measure(treatment['payload'])
    assert treatment['context_preflight']['within_budget'], 'Treatment exceeds fixed context'
    # All other messages/options and every non-topology public field are exact.
    restored = deepcopy(treatment['payload'])
    restored['messages'][1] = control['payload']['messages'][1]
    assert restored == control['payload']
    return [control, treatment]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-only', action='store_true')
    p.add_argument('--plan', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.prepare_only == bool(a.plan): p.error('Choose --prepare-only or --plan')
    out = a.out.resolve()
    if out.exists(): p.error('Output exists; no overwrite/resume/retry')
    with acquire(ROOT):
        check_other_runners()
        selected = branches(ContextGuard(ROOT))
        current = {'schema_version': 1, 'official_benchmark': False,
                   'scope': 'BGP02 frozen source r1 x two topology representations; A2 one repair each',
                   'max_generation_calls': 2, 'interpreter': sys.executable,
                   'branches': selected, 'settings': SETTINGS,
                   'prompt_catalog': read(ROOT/'prompts/variants.json'),
                   'protected_hashes': protected_hashes(), 'code_hashes': code_hashes()}
        if a.prepare_only:
            out.mkdir(parents=True)
            save(out/'plan.json', current)
            for b in selected:
                d = out/b['label']; d.mkdir()
                save(d/'request.json', b['payload'])
                save(d/'context.json', b['context_preflight'])
            print(out/'plan.json')
            return 0
        plan = read(a.plan)
        if current != plan: p.error('Prepared source/input/code/settings changed; prepare a new plan')
        v.lab.require_root()
        out.mkdir(parents=True); save(out/'plan.json', plan)
        return run(plan, out)


if __name__ == '__main__': sys.exit(main())
