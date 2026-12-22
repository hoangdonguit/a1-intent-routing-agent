"""Install the pinned official Containerlab binary under runs/tools, without sudo."""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    lock = json.loads((ROOT / 'labs/triangle3/images.lock.json').read_text())['containerlab']
    directory = ROOT / f'runs/tools/containerlab-{lock["version"]}'
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / 'release.tar.gz'
    target = directory / 'containerlab'
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != lock['binary_sha256']:
            raise SystemExit('Existing binary checksum mismatch; refusing overwrite')
        print(f'Already installed and verified: {target}')
        return
    subprocess.run(['curl', '-fL', '--max-time', '180', lock['archive_url'], '-o', str(archive)],
                   check=True, timeout=190)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != lock['archive_sha256']:
        raise SystemExit('Archive checksum mismatch; refusing installation')
    with tarfile.open(archive) as tar:
        member = tar.getmember('containerlab')
        if not member.isfile():
            raise SystemExit('Expected a regular containerlab binary')
        data = tar.extractfile(member).read()
    if hashlib.sha256(data).hexdigest() != lock['binary_sha256']:
        raise SystemExit('Binary checksum mismatch; refusing installation')
    target.write_bytes(data)
    target.chmod(0o755)
    print(f'Installed pinned Containerlab {lock["version"]}: {target}')


if __name__ == '__main__':
    main()
