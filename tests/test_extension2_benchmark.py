import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
import build_extension_benchmark as xb  # noqa: E402
import validate_extension_benchmark as val  # noqa: E402

EXT2 = ROOT / 'data/extension2'


class Extension2Test(unittest.TestCase):
    def test_contracts_and_counts(self):
        r = val.validate(EXT2)
        self.assertEqual(r['errors'], [])
        self.assertEqual(r['counts'], {'static': 6, 'path_regression': 6, 'ospf': 5})

    def test_no_overlap_with_any_earlier_case(self):
        seen = xb.existing_fingerprints()
        for f in (ROOT / 'data/extension').glob('*/public.json'):
            j = json.loads(f.read_text()); seen.add(xb.fingerprint(j['task_group'], j['specification']))
        for f in EXT2.glob('*/public.json'):
            j = json.loads(f.read_text())
            self.assertNotIn(xb.fingerprint(j['task_group'], j['specification']), seen, f)

    def test_regeneration_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'again'
            subprocess.run([sys.executable, str(ROOT / 'scripts/build_extension2_benchmark.py'), '--out', str(out)], check=True,
                           capture_output=True)
            for d in EXT2.iterdir():
                if d.is_dir():
                    for f in d.rglob('*'):
                        if f.is_file():
                            self.assertEqual(f.read_bytes(), (out / d.name / f.relative_to(d)).read_bytes(), f)

    def test_six_cases_on_sixrouter_ospf_on_triangle(self):
        m = json.loads((EXT2 / 'manifest.json').read_text())['entries']
        for e in m:
            self.assertEqual(e['topology'], 'triangle3' if e['task_group'] == 'ospf' else 'sixrouter')


if __name__ == '__main__':
    unittest.main()
