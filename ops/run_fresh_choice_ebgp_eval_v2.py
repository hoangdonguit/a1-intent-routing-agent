"""Row eBGP-eval v2 (docs/GIAO_THUC_PHU_LUC_1e.md, section "eBGP-eval v2"). Same row as ops/run_fresh_choice_ebgp_eval.py
(imported unchanged), new run/prep folders. Fix of a wiring defect found in run -01: the eBGP grading chain
ops/fresh_bgp_dev.py is dev-only (public_data/case_scope hard-code split 'dev'; bgp_hybrid_eval.load_case refuses any
case other than the two dev eBGP cases), so every evaluation eBGP candidate raised StopIteration after generation and
was retained as E (operation_blocked). Here, for evaluation cases only: public data and case scope are read from the
case's own split, and the same hybrid eBGP evaluator as dev v10 (src/a1_intent_routing/bgp_hybrid_eval.py: syntax, Batfish,
lab, bgp_export_tester; the official evaluator lacks bgp_export_tester, which the eBGP admission requires) loads the case
from its own split instead of refusing it. Because that evaluator was never run on the evaluation cases, its own controls
(scripts/eval_ebgp_hybrid_controls.py: reference pass, base not pass, 6 cases, no model) must hold for every case before
freeze/run. No locked file is edited; run -01 stays closed with its 2 E."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'ops')]
import run_fresh_choice_ebgp_eval as v1

ext_v14 = v1.ext_v14
ec = ext_v14.ec
bgp = ext_v14.runner.bgp
admission = bgp.admission
from a1_intent_routing import bgp_hybrid_eval as hybrid
from a1_intent_routing.contracts import Topology
import json

GRADING = 'bgp_hybrid_eval (as dev v10) with split-aware load_case; hybrid controls required'
HYBRID_CONTROLS = ROOT / 'runs/eval-ebgp-hybrid-controls-20261223-01/summary.json'

ROW = ext_v14.Row('eval_ebgp_v2', 'evaluation', v1.ROW.controls,
                  ROOT / 'runs/fresh-choice-eval_ebgp-prep-20261223-02', ROOT / 'runs/fresh-choice-eval_ebgp-20261223-02',
                  repeats=1, entry_files=[*v1.ROW.entry_files, Path(__file__), ROOT / 'ops/run_fresh_choice_ebgp_eval_v2.sh'])


def public_data(cid):
    return ext_v14.benchmark.load_public(ROOT, cid, ec.split_of(cid))


def case_scope(cid):
    split = ec.split_of(cid)
    public = public_data(cid)[0]
    entry = next(e for e in bgp.read(ROOT / 'data/benchmark/manifest.json')['entries'] if e['case_id'] == cid and e['split'] == split)
    d = ROOT / entry['path']
    inputs = [d / 'public.json', d / 'oracle.json', (d / public['topology']).resolve(), *list((d / 'base').glob('*.conf')),
              ROOT / 'labs/sixrouter/images.lock.json']
    return admission.ir_hash({'case': cid, 'files': {str(p): bgp.sha(p) for p in inputs},
                              'grader': {p: bgp.sha(ROOT / p) for p in bgp.verified.GRADERS}})


def load_case(root, cid):
    root = Path(root)
    split = ec.split_of(cid)
    if not ('ebgp_prefix' in cid and split in ('dev', 'evaluation')):
        raise ValueError('Hybrid evaluator: eBGP dev/evaluation cases only')
    m = json.loads((root / 'data/benchmark/manifest.json').read_text())
    entry = next(e for e in m['entries'] if e['case_id'] == cid and e['split'] == split)
    d = root / entry['path']
    public = json.loads((d / 'public.json').read_text())
    t = Topology.from_dict(json.loads((d / public['topology']).read_text()))
    base = {n.name: (d / 'base' / f'{n.name}.conf').read_text() for n in t.nodes if n.kind == 'router'}
    return public, t, base, d


def require_hybrid_controls(row):
    s = json.loads(HYBRID_CONTROLS.read_text()) if HYBRID_CONTROLS.exists() else {}
    cases = [e['case_id'] for e in ext_v14.entries(row)]
    bad = [c for c in cases if c not in s.get('usable', [])]
    if s.get('status') != 'completed' or bad:
        raise RuntimeError('Hybrid evaluator controls missing or failed for: ' + ', '.join(bad or cases))


_fix = ext_v14._fix_manifest


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value['grading'] = GRADING
        value['previous_run'] = 'runs/fresh-choice-eval_ebgp-20261223-01 (closed: 2/2 E from the dev-only grading chain)'
    return value


bgp.public_data, bgp.case_scope, hybrid.load_case = public_data, case_scope, load_case
ext_v14._fix_manifest = fix_manifest

if __name__ == '__main__':
    if sys.argv[1:2] and sys.argv[1] in ('freeze-ext', 'run', 'resume'):
        require_hybrid_controls(ROW)
    ext_v14.main(ROW, sys.argv[1:])
