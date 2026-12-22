"""Fetch the pinned upstream checkout in ignored runs/ and apply reviewed patches."""
import subprocess,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
COMMIT='8d5c424ef4395cf6003b7a1846c03a16fd6bdc20'
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,default=ROOT/'runs/dependencies/synet-v2');args=parser.parse_args()
checkout=args.out.resolve()
if checkout.exists():raise SystemExit(f'Refusing to overwrite existing checkout: {checkout}')
checkout.parent.mkdir(parents=True,exist_ok=True)
def run(args,cwd=ROOT):subprocess.run(args,cwd=cwd,check=True,timeout=180)
run(['git','clone','https://github.com/nsg-ethz/synet.git',str(checkout)])
run(['git','checkout','--detach',COMMIT],checkout)
for patch in ('z3-finite-model.patch','export-model.patch','seed.patch'):
 run(['git','apply','--check',str(ROOT/'tools/synet'/patch)],checkout)
 run(['git','apply',str(ROOT/'tools/synet'/patch)],checkout)
run(['docker','build','-t','a1-synet:py27-z3-4.8.5','tools/synet'])
print(checkout)
