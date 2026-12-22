import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('compiler_lab',Path(__file__).with_name('run_bgp_compiler_lab.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class CompilerProvenanceTest(unittest.TestCase):
    def test_literal_provenance_rejects_semantic_changes(self):
        with tempfile.TemporaryDirectory() as name:
            raw=Path(name)/'raw';compiled=Path(name)/'compiled';raw.mkdir();compiled.mkdir()
            text='hostname R1\nrouter bgp 64512\nneighbor 192.0.2.2 remote-as 64513\naddress-family ipv4 unicast\n network 203.0.113.0/24\nexit-address-family\nexit\n'
            (raw/'R1.conf').write_text(text);normalized,_=m.canonicalize(text);(compiled/'R1.conf').write_text(normalized)
            m.verify_transform(raw,compiled)
            (compiled/'R1.conf').write_text(normalized.replace('64513','64514'))
            with self.assertRaisesRegex(RuntimeError,'provenance'):m.verify_transform(raw,compiled)

    def test_partial_or_empty_materialization_is_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            raw=Path(name)/'raw';compiled=Path(name)/'compiled';raw.mkdir();compiled.mkdir()
            with self.assertRaises(RuntimeError):m.verify_transform(raw,compiled)
            (raw/'R1.conf').write_text('hostname R1\n')
            with self.assertRaises(RuntimeError):m.verify_transform(raw,compiled)

if __name__=='__main__':unittest.main()
