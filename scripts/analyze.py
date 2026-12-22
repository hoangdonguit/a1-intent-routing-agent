import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from a1_intent_routing.analysis import paired_bootstrap
p=argparse.ArgumentParser();p.add_argument('records',type=Path);p.add_argument('--left',choices=['B0','B1','A1','A2'],required=True);p.add_argument('--right',choices=['B0','B1','A1','A2'],required=True);a=p.parse_args()
print(json.dumps(paired_bootstrap(json.loads(a.records.read_text()),a.left,a.right),indent=2))
