"""One initial call with generic IPv4-prefix schema constraints, no answers."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
import fresh_bgp_output_probe as probe
import fresh_bgp_dev_v2 as v2
from copy import deepcopy
original=probe.old.read
source=probe.old.OUT/'initial/dev_ebgp_prefix_02/payload.json'
def read(path):
    value=original(path)
    if Path(path)==source:
        return v2.initial_request(value,{'model':value['model'],'options':value['options'],'keep_alive':value['keep_alive'],'think':value['think']},value['messages'][0]['content'],probe.old.public_data('dev_ebgp_prefix_02')[3])
    return value
probe.OUT=ROOT/'runs/fresh-bgp-output-schema-probe-20261206-01'
probe.old.read=read
if __name__=='__main__':probe.main()
