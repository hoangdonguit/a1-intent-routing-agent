"""Wiring for runs on the extension-2 cases (data/extension2, hạng mục 5, docs/GIAO_THUC_PHU_LUC_1h.md). New file.

Imported before any row module: patches ops/ext_common (through ops/ext_v14, both unchanged on disk) so that the merged
manifest served to the locked evaluator/loader also holds the extension-2 entries (split 'extension'), and so that the
row splits 'ext2_six' (12 static/path cases on sixrouter) and 'ext2_tri_ospf' (5 fresh OSPF cases on triangle3) resolve
to those entries. Grader code, oracles and topologies are unchanged; case ids start with 'extension_', so
ext_common.split_of maps them to 'extension' as for the first extension set.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import ext_v14

ec = ext_v14.ec
EXT2 = ROOT / 'data/extension2'
MERGED2 = EXT2 / 'merged-manifest-v1.json'
SPLITS = {'ext2_six': 'extension_six_', 'ext2_tri_ospf': 'extension_tri_ospf_'}
_merged, _entries = ec.merged_manifest, ec.entries


def merged_manifest():
    value = _merged()
    ext2 = json.loads((EXT2 / 'manifest.json').read_text())['entries']
    value['entries'] = value['entries'] + [dict(e, split='extension') for e in ext2]
    value['note'] = value['note'] + '; plus data/extension2 (extension-2)'
    return value


def entries(name):
    if name in SPLITS:
        rows = json.loads(MERGED2.read_text())['entries']
        return [e for e in rows if e['split'] == 'extension' and e['case_id'].startswith(SPLITS[name])]
    return _entries(name)


def cases(name):
    return [e['case_id'] for e in entries(name)]


ec.merged_manifest, ec.MERGED, ec.entries = merged_manifest, MERGED2, entries
ec.write_merged()
