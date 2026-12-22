"""Prepare/check/run a new 72-trial dev recipe; preserve original results and defaults."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
import run_benchmark as runner
from a1_intent_routing.recipes import recipe_request
from a1_intent_routing.context import ContextGuard
from a1_intent_routing.benchmark import effective_settings

OUT=ROOT/'runs/dev-task-aware-controlled-20261118'
AUDIT=ROOT/'results/dev-readiness-completed-20261117/audit.json'
FREEZE=ROOT/'runs/dev-task-aware-controlled-20261118-freeze.json'
ALLOWED_GENERATOR_CHANGES={'src/a1_intent_routing/agent.py','src/a1_intent_routing/context.py','scripts/run_benchmark.py'}


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def readiness():
    audit=read(AUDIT);deltas={}
    for name,digest in audit['source_sha256'].items():
        path=Path(name);actual=sha(path)
        if actual==digest:continue
        relative=str(path.relative_to(ROOT))
        if relative not in ALLOWED_GENERATOR_CHANGES:raise RuntimeError('Grading/input readiness changed: '+relative)
        deltas[relative]={'before':digest,'after':actual,'kind':'generation/feedback controller only; independent verifier unchanged'}
    for name,digest in {**audit['reference_evidence_sha256'],**audit['readiness_evidence_sha256']}.items():
        if sha(Path(name))!=digest:raise RuntimeError('Readiness evidence changed: '+name)
    return audit,deltas


def command(audit):
    return ['--split','dev','--method','B1','A1','A2','--repeat','3','--input-mode','vietnamese',
            '--task-recipe','task-aware-dev-v1','--context-window','12288','--output-budget','3072',
            '--generation-timeout','900','--reference-evidence',audit['reference_root'],
            '--fault-evidence',audit['fault_evidence'],'--out',str(OUT)]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','check','run']);a=p.parse_args()
    audit,deltas=readiness();args=command(audit)
    if a.action=='prepare':
        if OUT.exists() or FREEZE.exists():raise RuntimeError('Preserve existing frozen run; no overwrite')
        settings=effective_settings(runner.SETTINGS,3072,12288);settings['generation_timeout_seconds']=900
        entries=[e for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['split']=='dev']
        guard=ContextGuard(ROOT);requests=[]
        for entry in entries:
            _,_,request,metadata=recipe_request(ROOT,entry['case_id'],'dev','vietnamese',settings)
            measured=guard.measure(request)
            if not measured['within_budget']:raise RuntimeError('Initial request exceeds context')
            requests.append((entry['case_id'],request,metadata,measured))
        sys.argv=['run_benchmark',*args,'--manifest-only'];assert runner.main()==0
        directory=OUT/'initial-requests';directory.mkdir()
        for cid,request,metadata,measured in requests:
            save(directory/(cid+'.json'),request);save(directory/(cid+'-metadata.json'),{'selection':metadata,'context':measured})
        manifest=read(OUT/'manifest.json')
        assert len(manifest['cases'])==8 and manifest['repeats']==3 and manifest['methods']==['B1','A1','A2']
        evidence={**audit['reference_evidence_sha256'],**audit['readiness_evidence_sha256']}
        evidence[str(AUDIT)]=sha(AUDIT)
        save(FREEZE,{'scope':'New composite dev experiment, 72trials, at most312calls; not primary/re-evaluation or single-factor comparison with old versions',
             'manifest_sha256':sha(OUT/'manifest.json'),'source_sha256':manifest['hashes'],
             'ops_sha256':{str(path):sha(path) for path in [Path(__file__).resolve(),ROOT/'ops/frozen_run_control.py']},
             'preview_sha256':{str(path):sha(path) for path in directory.glob('*.json')},'evidence_sha256':evidence,
             'readiness_generator_deltas':deltas,'index_sha256_at_prepare':sha(ROOT/'.git/index')})
    frozen=read(FREEZE)
    if sha(OUT/'manifest.json')!=frozen['manifest_sha256']:raise RuntimeError('Run manifest changed')
    for name,digest in frozen['source_sha256'].items():
        if sha(ROOT/name)!=digest:raise RuntimeError('Frozen experiment source changed: '+name)
    for group in ('ops_sha256','preview_sha256','evidence_sha256'):
        for name,digest in frozen[group].items():
            if sha(Path(name))!=digest:raise RuntimeError('Frozen '+group+' changed: '+name)
    print('Ready:72devtrials, same initial input/model/prompt/options per case acrossB1/A1/A2. B1onecall;agentsmax5repairs. No eval or primary writes.',flush=True)
    if a.action!='run':return 0
    if os.geteuid()!=0:p.error('Use terminal sudo for real clean lab evaluation')
    python=ROOT/'runs/batfish-venv/bin/python'
    subprocess.run([str(python),str(ROOT/'scripts/ollama_local.py'),'start'],check=True,cwd=ROOT)
    subprocess.run([str(python),str(ROOT/'scripts/batfish_health.py'),'--start','--out',str(OUT/'startup-health')],check=True,cwd=ROOT)
    sys.argv=['run_benchmark',*args,'--resume']
    with (OUT/'terminal.log').open('x') as log:
        # The common runner remains the process pause/resume operates on.
        process=subprocess.Popen([str(python),str(ROOT/'scripts/run_benchmark.py'),*args,'--resume'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        with process:
            for line in process.stdout:print(line,end='',flush=True);log.write(line);log.flush()
            return process.wait()


if __name__=='__main__':raise SystemExit(main())
