"""Compatibility CLI for development experiments; now uses guarded proposal-aligned v2.

The unguarded legacy source is preserved with its raw run in
runs/implementation-audit/legacy-pilot-code/. No legacy result is overwritten.
"""
import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 raise SystemExit(subprocess.call([sys.executable,str(ROOT/'scripts/run_benchmark.py'),'--split','dev',*sys.argv[1:]]))
