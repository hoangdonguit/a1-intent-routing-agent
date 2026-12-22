"""Full grader for one literal action output; no generation or silent retry."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import probe_bgp_actions as probe
import replay_bgp_7b_pair as lab
from a1_intent_routing.bgp_actions import apply
from a1_intent_routing.bgp_plan import unique_json, render
from a1_intent_routing.bgp_hybrid_eval import dump, load_case

OUT = ROOT / 'runs/bgp-actions-full-lab-20261122-01'


def prepare():
    plan = probe.checked()
    summary = json.loads((probe.OUT / 'summary.json').read_text())
    if not summary.get('raw_schema_valid') or summary.get('syntax_status') != 'pass' or summary.get('scope_status') != 'pass':
        raise RuntimeError('No syntax/scope-valid action candidate')
    if not summary.get('network_decisions_changed'):
        raise RuntimeError('Exact no-op does not require new lab replay')
    raw = json.loads((probe.OUT / 'raw-response.json').read_text())
    update = json.loads((probe.OUT / 'actions.json').read_text())
    candidate = json.loads((probe.OUT / 'ir.json').read_text())
    compiler = apply
    if plan.get('output_contract') == 'bgp-inline-policy-actions-v1':
        from a1_intent_routing.bgp_inline_policy import apply as compiler
    if unique_json(raw['message']['content']) != update or compiler(plan['parent'], update) != candidate:
        raise RuntimeError('Literal raw actions/materialization mismatch')
    _, _, base, _ = load_case(ROOT, plan['case_id'])
    for name, text in render(candidate, base).items():
        if (probe.OUT / 'configs' / (name + '.conf')).read_text() != text:
            raise RuntimeError('Rendered config mismatch')
    files = dict(plan['files'])
    sources = [p for p in probe.OUT.rglob('*') if p.is_file() and p.name != 'terminal.log']
    sources += [Path(__file__).resolve(), ROOT / 'ops/replay_bgp_7b_pair.py',
                ROOT / 'scripts/lab.py', ROOT / 'scripts/six_lab.py', ROOT / 'scripts/batfish_health.py']
    files.update({str(p.relative_to(ROOT)): probe.pair.sha(p) for p in sources})
    OUT.mkdir(parents=True, exist_ok=False)
    dump(OUT / 'plan.json', {'version': 'bgp-actions-full-grader-v1', 'case_id': plan['case_id'],
          'source_probe': str(probe.OUT),
          'entries': [{'method': 'A2', 'configs': str(probe.OUT / 'configs')}],
          'new_model_calls': 0, 'primary_updated': False, 'files': files})
    (OUT / 'plan.sha256').write_text(probe.pair.sha(OUT / 'plan.json') + '\n')
    dump(OUT / 'state.json', {'completed': {}, 'restore': None})
    print('Prepared one source-verified action candidate; no generation.')


def main():
    global OUT
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('action', choices=['prepare', 'check', 'run', 'stop', 'resume', 'status'])
    parser.add_argument('--probe', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.probe:
        probe.OUT = args.probe.resolve()
    if args.out:
        OUT = args.out.resolve()
    lab.OUT = OUT
    if args.action == 'prepare':
        prepare()
    elif args.action == 'check':
        lab.checked()
        print('Action replay source/config hashes verified.')
    elif args.action == 'stop':
        (OUT / 'STOP').touch()
    elif args.action == 'status':
        print((OUT / 'state.json').read_text())
    else:
        if args.action == 'resume':
            (OUT / 'STOP').unlink(missing_ok=True)
        lab.run()


if __name__ == '__main__':
    main()
