"""Shared wiring for runs on the M6 extension cases (ext-dev / ext-holdout) and for the ECMP policy v2. New file.

The evaluator and loader read `ROOT/'data/benchmark/manifest.json'`. Instead of editing them, this module serves a merged
manifest (benchmark entries unchanged + extension entries with split 'extension') through a Path subclass bound to the
evaluator's ROOT at runtime. Grader code, oracles and topologies are unchanged.

ECMP policy v2 (declared in docs/GIAO_THUC_DANH_GIA.md addendum before any run that uses it): when the only
environment_error checks are lab `*.ecmp` "multipath detected" and Batfish reports a definitive `path` violation for the
same candidate, the candidate is a fail (one observed wrong branch disproves "all paths follow"), so repair continues.
Any other environment_error (isolation, timeout, tool failure) stays environment_error.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
EXT = ROOT / 'data/extension'
SPLIT = EXT / 'split-v1.json'
MERGED = EXT / 'merged-manifest-v1.json'
REL = 'data/benchmark/manifest.json'
ECMP_POLICY = 'ecmp-v2: Batfish definitive path violation overrides lab multipath-unknown'


def merged_manifest():
    base = json.loads((ROOT / REL).read_text())
    ext = json.loads((EXT / 'manifest.json').read_text())['entries']
    value = dict(base)
    value['entries'] = base['entries'] + [dict(e, split='extension') for e in ext]
    value['note'] = 'runtime merge for extension runs; data/benchmark/manifest.json is unchanged'
    return value


def write_merged():
    text = json.dumps(merged_manifest(), indent=2, ensure_ascii=False) + '\n'
    if not MERGED.exists() or MERGED.read_text() != text:
        MERGED.write_text(text)
    return MERGED


class RedirectRoot(type(ROOT)):
    """ROOT whose `/ 'data/benchmark/manifest.json'` is the merged manifest; every other join is unchanged."""

    def __truediv__(self, key):
        if Path(self) == ROOT and str(key) == REL:
            return MERGED
        return Path(super().__truediv__(key))


def split_cases(name, groups=('static', 'ospf', 'path_regression')):
    value = json.loads(SPLIT.read_text())['groups']
    return [c for g in groups for c in value[g][name]]


def entries(name):
    wanted = set(split_cases(name))
    rows = json.loads(MERGED.read_text())['entries']
    return [e for e in rows if e['split'] == 'extension' and e['case_id'] in wanted]


def split_of(cid):
    cid = str(cid)
    return 'extension' if cid.startswith('extension_') else 'evaluation' if cid.startswith('evaluation_') else 'dev'


def ecmp_v2(result):
    if result.get('status') != 'environment_error':
        return result
    checks = [c for r in result.get('reports', []) for c in r.get('checks', [])]
    unknown = [c for c in checks if c.get('status') == 'environment_error']
    other_errors = [e for e in result.get('errors', []) if e.get('property') == 'evaluator_environment']
    ecmp_only = unknown and all(str(c.get('property', '')).endswith('.ecmp') and c.get('observed') == 'multipath detected'
                                for c in unknown)
    batfish_fail = any(c.get('tool') == 'batfish_verifier' and 'path' in str(c.get('property', '')) and c.get('status') == 'fail'
                       for c in checks) or any(r.get('tool') == 'batfish_verifier' and any(
                           'path' in str(c.get('property', '')) and c.get('status') == 'fail' for c in r.get('checks', []))
                           for r in result.get('reports', []))
    if ecmp_only and batfish_fail and not other_errors:
        result = dict(result, status='fail', ecmp_policy=ECMP_POLICY, original_status='environment_error')
    return result


def install_evaluator():
    """Bind the evaluator and loader to the merged manifest. Returns benchmark_evaluator."""
    write_merged()
    import benchmark_evaluator
    from a1_intent_routing import benchmark
    benchmark_evaluator.ROOT = RedirectRoot(ROOT)

    def _path(*parts):  # benchmark.load_public does `root = Path(root)`: keep the redirect for ROOT only
        p = Path(*parts)
        return RedirectRoot(p) if p == ROOT else p

    benchmark.Path = _path
    load = benchmark.load_public

    def load_public(root, cid, split='dev'):
        return load(RedirectRoot(ROOT), cid, split_of(cid) if split in ('dev', 'evaluation', 'extension') else split)

    benchmark.load_public = load_public
    benchmark_evaluator.load_public = load_public
    return benchmark_evaluator
