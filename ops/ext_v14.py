"""Pipeline v14 ("P2") on extension cases: shared wiring for prepare/run entry points. New file; locked modules only imported.

Changes vs the L1 pipeline that ran on the 24 evaluation cases (motivated by docs/CHAN_DOAN_EVAL_L1.md, therefore
developed and tested only on the extension split, never on the 24 evaluation cases):
  1. static and path: prompt frr-system-v8-path-knowledge (v7 + forced-transit/one-route-per-destination knowledge);
     OSPF: prompt frr-system-v9-ospf-cost (v5 + lowest-cost/strict-tie knowledge); router_links for all three groups.
     Same initial payload for B1, A1 and A2.
  2. A2 only: path_deviation_feedback_v2 findings (first deviating router, required next hop from public topology,
     the candidate's own routes / OSPF costs) prepended to the existing A2 findings (<= 8 in total). A1 stays literal FAIL.
  3. ECMP policy v2 (ops/ext_common.ecmp_v2) for every method.
Same model (Qwen2.5-14B), options, temperature 0, seed 539, budget (<= 5 repairs), guard and stopping rules as eval L1.
Repeats: `REPEATS` per row (3 for holdout; dev rows may use 1, disclosed in the manifest, since temperature-0 repeats
are near-identical). Cases: the row's split from data/extension/split-v1.json minus cases whose controls failed.
"""
from pathlib import Path
import builtins
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import ext_common as ec

BE = ec.install_evaluator()  # merged manifest + loader redirect; grader code unchanged
import prepare_fresh_choice_dev_v2 as p2
import prepare_fresh_choice_dev_v9 as p9
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v4 as run4
from a1_intent_routing import benchmark
from a1_intent_routing import fresh_choice_controller as controller
from a1_intent_routing import fresh_choice_v2 as v2
from a1_intent_routing import path_deviation_feedback_v2 as pdv2
from a1_intent_routing.ollama_stream import StreamingClient

GROUPS = ('static', 'ospf', 'path_regression')
FRR_V14 = {'static': 'frr-system-v8-path-knowledge', 'ospf': 'frr-system-v9-ospf-cost',
           'path_regression': 'frr-system-v8-path-knowledge'}
ADJACENCY = ('static', 'ospf', 'path_regression', 'ebgp_prefix')
BGP_TREATMENT = 'bgp-fresh-host-source-v5'
REPAIR_PROMPT = ROOT / 'prompts/bgp-atomic-repair-v2.txt'
DEADLINE_SECONDS = 5400
MAX_DEVIATION = 3
V9_FILES = p9.my_files


class Row:
    def __init__(self, name, split, controls, prep_out, run_out, repeats, entry_files):
        self.name, self.split, self.controls = name, split, Path(controls)
        self.prep_out, self.run_out, self.repeats = Path(prep_out), Path(run_out), repeats
        self.entry_files = [Path(p) for p in entry_files]
        self.version = 'fresh-choice-p2-' + name


def usable(row):
    value = json.loads(row.controls.read_text())
    if value.get('status') != 'completed':
        raise RuntimeError('Extension controls not completed: ' + str(row.controls))
    return set(value['usable'])


def entries(row):
    ok = usable(row)
    return [e for e in ec.entries(row.split) if e['task_group'] in GROUPS and e['case_id'] in ok]


def load_public(root, cid, split='dev'):
    return benchmark.load_public(ec.ROOT, cid, ec.split_of(cid))


def model_request(root, cid, split, mode, settings, system_prompt=None):
    return benchmark.model_request(ec.ROOT, cid, ec.split_of(cid), mode, settings, system_prompt)


def my_files(row):
    files = V9_FILES()
    paths = [Path(__file__), ROOT / 'ops/ext_common.py', ROOT / 'scripts/split_extension.py', ROOT / 'scripts/extension_controls.py',
             ROOT / 'src/a1_intent_routing/path_deviation_feedback_v2.py', ROOT / 'prompts/frr-system-v8-path-knowledge.txt',
             ROOT / 'prompts/frr-system-v9-ospf-cost.txt', ec.SPLIT, ec.MERGED, row.controls, *row.entry_files]
    for p in paths:
        files[str(p.resolve())] = p2.sha(p)
    return files


def _patched(row, fn, out):
    names = ('VERSION', 'OUT', 'BGP_TREATMENT', 'BGP', 'my_files', 'ADJACENCY_GROUPS', 'FRR', 'load_public')
    saved = {n: getattr(p9, n) for n in names}
    saved_p2 = (p2.load_public, p2.model_request, p2.dev_entries)
    p9.VERSION, p9.OUT, p9.BGP_TREATMENT = row.version, row.prep_out, BGP_TREATMENT
    p9.BGP = {'control': BGP_TREATMENT, 'treatment': BGP_TREATMENT}
    p9.my_files = lambda: my_files(row)
    p9.ADJACENCY_GROUPS = ADJACENCY
    p9.FRR = {'control': dict(FRR_V14), 'treatment': dict(FRR_V14)}
    p9.load_public = load_public
    p2.load_public, p2.model_request, p2.dev_entries = load_public, model_request, lambda: entries(row)
    try:
        return fn(out)
    finally:
        for n, v in saved.items():
            setattr(p9, n, v)
        p2.load_public, p2.model_request, p2.dev_entries = saved_p2


def prepare_offline(row, out=None):
    return _patched(row, p9.prepare, Path(out or row.prep_out).resolve())


def check_offline(row, out=None):
    return _patched(row, p9.check, Path(out or row.prep_out).resolve())


def next_payload(initial, trial, public, topology, base):
    payload, binding, parent, frame = run4.next_payload(initial, trial, public, topology, base)
    if trial['method'] == 'A2' and public['task_group'] in GROUPS and trial['records']:
        d = Path(trial['records'][-1]['directory'])
        if (d / 'result.json').exists() and (d / 'configs').exists():
            configs = {p.stem: p.read_text() for p in (d / 'configs').glob('*.conf')}
            extra = pdv2.findings(configs, topology, json.loads((d / 'result.json').read_text()), MAX_DEVIATION)
            if extra:
                body = json.loads(payload['messages'][-1]['content'])
                body['errors'] = (extra + body.get('errors', []))[:8]
                payload['messages'][-1]['content'] = json.dumps(body, ensure_ascii=False, separators=(',', ':'))
    return payload, binding, parent, frame


class LongDeadlineClient(StreamingClient):
    def chat_once(self, payload, timeout, raw_path):
        return super().chat_once(payload, max(timeout, DEADLINE_SECONDS), raw_path)


def _fix_manifest(row, value):
    if isinstance(value, dict) and value.get('version') == row.version and 'cases' in value and 'trajectories' in value:
        value = dict(value)
        n = len(value['cases'])
        value.update(repeats=row.repeats, trajectories=n * 3 * row.repeats, max_calls=n * 13 * row.repeats)
        value['scope'] = f'extension split {row.split} (static/OSPF/path), pipeline P2 (v14); not the 24-case benchmark'
        value['selection_rule'] = ('ext_dev: development, may inform a P2 revision before the holdout is run; '
                                   'ext_holdout: run once per declared row, nothing tuned on it')
        value['pipeline_p2'] = {'frr_prompts': FRR_V14, 'router_links_groups': list(ADJACENCY),
                                'a2_extra_feedback': pdv2.VERSION, 'ecmp_policy': ec.ECMP_POLICY,
                                'controls': str(row.controls)}
        if row.repeats != 3:
            value['repeats_note'] = 'dev row: 1 repeat per case/method (temperature 0; repeats near-identical); disclosed'
        value['files'].update({str(p.resolve()): p2.sha(p) for p in (ec.MERGED, ec.SPLIT, row.controls)})
    if isinstance(value, dict) and set(value) >= {'calls_started', 'trajectories', 'planned'} and not value['trajectories']:
        value = dict(value, planned=len(entries(row)) * 3 * row.repeats)
    return value


def install_runner(row):
    runner.entries = lambda: entries(row)
    runner.evaluate = lambda cid, configs, directory: ec.ecmp_v2(BE.evaluate(cid, ec.split_of(cid), configs, directory))
    runner.load_public = load_public
    original = runner.save
    runner.save = lambda path, value: original(path, _fix_manifest(row, value) if Path(path).name in ('manifest.json', 'state.json') else value)
    if row.repeats != 3:
        runner.range = lambda n, *a: builtins.range(row.repeats) if (n == 3 and not a) else builtins.range(n, *a)
    for module in (p2, p9):
        module.load_public = load_public
    p2.model_request = model_request
    p2.dev_entries = lambda: entries(row)
    v2.VERSION, v2.BGP_PROMPT = row.version, BGP_TREATMENT
    controller.ATOMIC_PROMPT = REPAIR_PROMPT.read_text().strip()
    runner.StreamingClient = LongDeadlineClient
    runner.prep.MODEL, runner.prep.DIGEST = p9.MODEL, p9.DIGEST
    runner.OUT = row.run_out
    runner.prep.OUT, runner.prep.GROUPS = row.prep_out, ()
    runner.prep.check = lambda prep_dir: check_offline(row, prep_dir)
    runner.next_payload = next_payload


def freeze_ext(row, out):
    manifest = runner.check(out)
    ok = usable(row)
    missing = [c for c in manifest['cases'] if (c['case_id'] if isinstance(c, dict) else c) not in ok]
    if missing:
        raise RuntimeError('Cases without passing controls: ' + ', '.join(map(str, missing)))
    runner.save(out / 'freeze.json', {'manifest_sha256': runner.sha(out / 'manifest.json'),
                                      'files': {str(row.controls.resolve()): runner.sha(row.controls)},
                                      'calibration_basis': f'{row.controls}: reference pass and base fail for every selected case',
                                      'current_operational_health_required': True})
    print('Extension freeze recorded (controls hashed); zero generation. Cases:', len(manifest['cases']))


def main(row, argv):
    if argv[:1] == ['prepare-offline']:
        return prepare_offline(row)
    if argv[:1] == ['check-offline']:
        return check_offline(row)
    install_runner(row)
    if argv[:1] == ['freeze-ext']:
        return freeze_ext(row, row.run_out)
    sys.argv = [sys.argv[0]] + argv
    runner.main()
