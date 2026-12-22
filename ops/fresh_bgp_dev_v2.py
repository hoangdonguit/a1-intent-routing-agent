"""Versioned initial budget fix; frozen v1 controller and grader unchanged."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ops'))
import fresh_bgp_dev as runner
from copy import deepcopy
OUT=ROOT/'runs/fresh-bgp-prepost-dev-v2-20261206-01'
INITIAL_BUDGET=4096
_original_initial=runner.flow.initial_request
_original_patch=runner.flow.patch_request
_original_output_repair=runner.flow.output_repair_request

def initial_request(*args,**kwargs):
    payload=_original_initial(*args,**kwargs)
    payload['options']['num_predict']=INITIAL_BUDGET
    octet=r'(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])'
    prefix={'type':'string','pattern':r'^'+octet+r'(\.'+octet+r'){3}/(3[0-2]|[12]?[0-9])$'}
    payload['format']['properties']['policies']['items']['properties']['rules']['items']['properties']['prefix']=deepcopy(prefix)
    payload['format']['properties']['devices']['items']['properties']['originate']['items']=deepcopy(prefix)
    return payload

def patch_request(initial,*args,**kwargs):
    initial=deepcopy(initial)
    # Full-IR budget must never leak into Control atomic patches.
    initial['options']['num_predict']=1536
    return _original_patch(initial,*args,**kwargs)

def output_repair_request(initial,last_text,result,guard):
    from a1_intent_routing.bgp_ir_diagnostics import report_with_findings
    devices=set(initial['format']['properties']['devices']['items']['properties']['id']['enum'])
    return _original_output_repair(initial,last_text,report_with_findings(result,last_text,devices),guard)

def configure():
    runner.OUT=OUT
    runner.flow.VERSION='fresh-bgp-control-atomic-prepost-v2-initial4096'
    runner.flow.initial_request=initial_request
    runner.flow.patch_request=patch_request
    runner.flow.output_repair_request=output_repair_request

def prepare():
    probe=runner.read(ROOT/'runs/fresh-bgp-output-schema-repair-probe-20261206-01/summary.json')
    if probe.get('done_reason')!='stop' or probe['status']!='pass':raise RuntimeError('Complete validated/renderable output not yet proved')
    runner.prepare()
    m=runner.read(OUT/'manifest.json')
    m['initial_options']=deepcopy(m['options']);m['initial_options']['num_predict']=INITIAL_BUDGET
    m['patch_options']=deepcopy(m['options'])
    m['delta_from_v1']='Initial/full-output-repair budget4096 plus IPv4-prefix schema constraints and aggregated actual IR contract errors; atomic Control unchanged1536. Separate dev diagnostic, not direct same-budget comparison.'
    for p in [Path(__file__),ROOT/'ops/run_fresh_bgp_dev_v2.sh',ROOT/'tests/test_fresh_bgp_v2_budget.py',ROOT/'src/a1_intent_routing/bgp_ir_diagnostics.py',ROOT/'tests/test_bgp_ir_diagnostics.py',ROOT/'runs/fresh-bgp-output4096-probe-20261206-01/summary.json',ROOT/'runs/fresh-bgp-output4096-probe-20261206-01/raw-response.json',ROOT/'runs/fresh-bgp-output-schema-probe-20261206-01/summary.json',ROOT/'runs/fresh-bgp-output-schema-probe-20261206-01/raw-response.json',ROOT/'runs/fresh-bgp-output-schema-repair-probe-20261206-01/summary.json',ROOT/'runs/fresh-bgp-output-schema-repair-probe-20261206-01/raw-response.json']:
        m['files'][str(p.relative_to(ROOT))]=runner.sha(p)
    runner.save(OUT/'manifest.json',m);(OUT/'manifest.sha256').write_text(runner.sha(OUT/'manifest.json')+'\n')

if __name__=='__main__':
    configure()
    if len(sys.argv)>1 and sys.argv[1]=='prepare':prepare()
    else:runner.main()
