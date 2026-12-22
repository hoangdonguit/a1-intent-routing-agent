"""Final bounded output diagnostic: aggregate actual defects, one call."""
import sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'ops'))
import fresh_bgp_output_repair_probe as probe
import fresh_bgp_dev_v2 as v2
probe.source=SimpleNamespace(OUT=ROOT/'runs/fresh-bgp-output4096-repair-probe-20261206-01')
probe.OUT=ROOT/'runs/fresh-bgp-output4096-aggregate-probe-20261206-01'
probe.output_repair_request=v2.output_repair_request
if __name__=='__main__':probe.main()
