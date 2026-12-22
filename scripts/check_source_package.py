"""Copy Git-eligible source to /tmp, exclude ignored runtime, run offline checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    args.out.mkdir(parents=True, exist_ok=False)
    destination = Path(tempfile.mkdtemp(prefix='a1-source-acceptance-'))
    names = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root).split(b'\0')
    hashes = {}
    for name in names:
        if not name:
            continue
        relative = Path(os.fsdecode(name))
        source = root/relative
        if not source.is_file() or source.is_symlink() or '__pycache__' in relative.parts or source.is_relative_to(args.out.resolve()):
            continue
        target = destination/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        hashes[str(relative)] = hashlib.sha256(source.read_bytes()).hexdigest()
    checks = []
    environment = dict(os.environ, PYTHONPATH=str(destination/'src'), PYTHONDONTWRITEBYTECODE='1')
    for command, label in [(['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], 'unit-contract'),
                           (['python3', 'scripts/validate_benchmark.py'], 'benchmark-contract'),
                           (['python3', 'scripts/run_benchmark.py', '--help'], 'runner-cli')]:
        result = subprocess.run(command, cwd=destination, env=environment, text=True, capture_output=True, timeout=90)
        (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
        checks.append({'command': command, 'label': label, 'exit_code': result.returncode})
    report = {'source_package': str(destination), 'files': len(hashes), 'source_sha256': hashes, 'checks': checks,
              'all_pass': all(r['exit_code'] == 0 for r in checks),
              'scope': 'source-only offline acceptance without .git/runs/models/references; not fresh-host lab acceptance'}
    (args.out/'summary.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'source_sha256'}))
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
