"""Row OSPF-cost-dev (hạng mục 3, docs/GIAO_THUC_PHU_LUC_1f.md): A2 only, the 4 OSPF ext_dev cases, 3 repeats,
Qwen2.5-14B; everything as in P2 (ops/ext_v14.py, imported unchanged) except that the A2 repair message also carries
OSPF cost-mechanism findings (src/a1_intent_routing/ospf_cost_feedback_v1.py), inserted right after the
path_deviation findings. Development row: it may inform the treatment later validated on new OSPF cases (hạng mục 5);
nothing is tuned on the 24 evaluation cases. Paired with A2 of P2-dev-OSPF (runs/fresh-choice-ext_dev_v14_ospf-20261221-01).
Entry point only."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops')]
import ext_v14
from a1_intent_routing import ospf_cost_feedback_v1 as cost

METHODS = ('A2',)
COST_LIMIT = 4
MAX_ERRORS = 8
ROW = ext_v14.Row('ospf_cost_dev', 'ext_dev', ROOT / 'results/extension-controls-v2-20261221.json',
                  ROOT / 'runs/fresh-choice-ospf_cost_dev-prep-20261224-01', ROOT / 'runs/fresh-choice-ospf_cost_dev-20261224-01',
                  repeats=3, entry_files=[Path(__file__), ROOT / 'ops/run_fresh_choice_ospf_cost_dev.sh',
                                          ROOT / 'src/a1_intent_routing/ospf_cost_feedback_v1.py'])
_next = ext_v14.next_payload
_fix = ext_v14._fix_manifest


def next_payload(initial, trial, public, topology, base):
    payload, binding, parent, frame = _next(initial, trial, public, topology, base)
    if trial['method'] == 'A2' and public['task_group'] == 'ospf' and trial['records']:
        d = Path(trial['records'][-1]['directory'])
        if (d / 'configs').exists():
            configs = {p.stem: p.read_text() for p in (d / 'configs').glob('*.conf')}
            extra = cost.findings(configs, topology, public['specification']['traffic'], COST_LIMIT)
            if extra:
                body = json.loads(payload['messages'][-1]['content'])
                errors = body.get('errors', [])
                k = sum(1 for e in errors if e.get('tool') == 'path_deviation')
                body['errors'] = (errors[:k] + extra + errors[k:])[:MAX_ERRORS]
                payload['messages'][-1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    return payload, binding, parent, frame


def fix_manifest(row, value):
    value = _fix(row, value)
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        n = len(value['cases'])
        value.update(methods=list(METHODS), trajectories=n * row.repeats, max_calls=n * 6 * row.repeats)
        value['scope'] = ('OSPF-cost-dev: ext_dev OSPF (4 cases), A2 only, P2 (v14) + OSPF cost-mechanism findings '
                          '(docs/GIAO_THUC_PHU_LUC_1f.md)')
        value['selection_rule'] = 'development row; may inform the treatment validated on new OSPF cases; not the eval'
        value['pipeline_p2']['a2_extra_feedback'] = [ext_v14.pdv2.VERSION, cost.VERSION]
        value['ospf_cost_feedback'] = {'limit': COST_LIMIT, 'max_errors': MAX_ERRORS, 'position': 'after path_deviation',
                                       'reference_row': 'runs/fresh-choice-ext_dev_v14_ospf-20261221-01 (A2)'}
    if isinstance(value, dict) and set(value) >= {'calls_started', 'trajectories', 'planned'} and not value['trajectories']:
        value = dict(value, planned=len(ext_v14.entries(row)) * len(METHODS) * row.repeats)
    return value


ext_v14.GROUPS = ('ospf',)
ext_v14.next_payload = next_payload
ext_v14._fix_manifest = fix_manifest
ext_v14.runner.METHODS = METHODS

if __name__ == '__main__':
    ext_v14.main(ROW, sys.argv[1:])
