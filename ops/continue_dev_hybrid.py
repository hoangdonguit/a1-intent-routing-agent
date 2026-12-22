"""Operational supervisor; frozen method/verdicts unchanged, reviewed stop only."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import run_dev_hybrid as runner

REVIEWED = 'f7458df65ad5317d5ed21eb7fd74b39a8ecbe285b9874cd298e5b32d706f901f'


def reviewed_static_stop(key, trajectory):
    if not key.startswith('dev_static_02--A2--') or trajectory.get('terminal') != 'tool_environment':
        return False
    records = trajectory.get('records', [])
    if not records or records[-1].get('candidate_hash') != REVIEWED:
        return False
    directory = Path(records[-1]['directory'])
    configs = {p.stem: p.read_text() for p in (directory / 'configs').glob('*.conf')}
    if runner.digest(configs) != REVIEWED:
        return False
    result = runner.read(directory / 'result.json')
    tools = {r['tool']: r['status'] for r in result.get('reports', [])}
    return (result['status'] == 'environment_error' and tools == {
        'syntax_checker': 'pass', 'protocol_scope': 'pass', 'lab_ping_tester': tools.get('lab_ping_tester'),
        'batfish_verifier': 'fail'} and tools['lab_ping_tester'] in ('fail', 'environment_error'))


def reviewed_bgp02_stop(key, trajectory):
    if not key.startswith('dev_ebgp_prefix_02--') or trajectory.get('terminal')!='tool_environment':
        return False
    records=trajectory.get('records', [])
    if not records:
        return False
    directory=Path(records[-1]['directory'])
    configs={p.stem:p.read_text() for p in (directory/'configs').glob('*.conf')}
    from a1_intent_routing.bgp_plan import semantic_digest
    from a1_intent_routing.bgp_inline_compiler_v3 import render
    try:
        plan=runner.read(directory/'ir.json')
        expected='e4f61ac827462124d8bda3ef165c9acc21e3230022629fc5a60f23cefffd5cdd'
        if semantic_digest(plan)!=expected or records[-1].get('candidate_hash')!=expected:
            return False
        _,_,_,base=runner.load_public(runner.ROOT,'dev_ebgp_prefix_02','dev')
        if configs!=render(plan,base):
            return False
    except (ValueError,KeyError,TypeError,OSError):
        return False
    result=runner.read(directory/'result.json')
    reports={r['tool']:r for r in result.get('reports', [])}
    if {k:r['status'] for k,r in reports.items()}!={
            'syntax_checker':'pass','protocol_scope':'pass','lab_ping_tester':'fail',
            'batfish_verifier':'environment_error','bgp_export_tester':'fail'}:
        return False
    env=[e for e in result.get('errors', []) if e.get('status')=='environment_error']
    unsupported=reports['batfish_verifier'].get('unsupported', [])
    return (result['status']=='environment_error' and len(env)==1 and
            env[0].get('tool')=='batfish_verifier' and env[0].get('property')=='bgp_origination_coverage'
            and bool(env[0].get('evidence')) and all(Path(p).is_file() for p in env[0]['evidence'])
            and len(unsupported)==1 and unsupported[0].startswith('Transit/nonconnected network origination:'))


def reviewed_stop(key, trajectory):
    if reviewed_bgp02_stop(key, trajectory):
        return True
    if reviewed_static_stop(key, trajectory):
        return True
    if not key.startswith('dev_ospf_01--') or trajectory.get('terminal') != 'tool_environment':
        return False
    records = trajectory.get('records', [])
    if not records:
        return False
    directory = Path(records[-1]['directory'])
    configs = {p.stem:p.read_text() for p in (directory/'configs').glob('*.conf')}
    if (set(configs) != {'R1','R2','R3'} or
            runner.digest(configs) != records[-1].get('candidate_hash') or
            any('ip address ' in text for text in configs.values())):
        return False
    result = runner.read(directory/'result.json')
    reports = {r['tool']:r for r in result.get('reports', [])}
    if result.get('disagreements') or {k:r['status'] for k,r in reports.items()} != {
            'syntax_checker':'pass', 'protocol_scope':'pass', 'lab_ping_tester':'fail',
            'batfish_verifier':'environment_error'}:
        return False
    env = [e for e in result.get('errors', []) if e.get('status')=='environment_error']
    known = (result['status']=='environment_error' and len(env)==2 and
            {e.get('property') for e in env}=={'initIssues','parse_warnings'} and
            all(e.get('tool')=='batfish_verifier' and isinstance(e.get('observed'),list)
                and e['observed'] and e.get('evidence')
                and all(Path(p).is_file() for p in e['evidence']) for e in env))
    if not known:
        return False
    for error in env:
        for observation in error['observed']:
            if error['property']=='initIssues':
                if (observation.get('Type')!='Parse warning' or
                        observation.get('Details')!='interface eth3 is not defined'):
                    return False
            elif observation.get('Comment')!='interface eth3 is not defined':
                return False
    return True


def main():
    if os.geteuid() != 0:
        raise RuntimeError('Run using terminal launcher/sudo')
    runner.checked(True)
    journal = runner.OUT / ('supervisor-' + str(time.time_ns()))
    journal.mkdir()
    interrupted = False
    def stop(*unused):
        nonlocal interrupted
        interrupted = True
        (runner.OUT / 'STOP').touch()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    used = 0
    for session in range(72):
        before = runner.read(runner.OUT / 'state.json')
        if before.get('inflight') or before['restore']['status'] != 'pass':
            raise RuntimeError('Require completed restore and no inflight')
        if interrupted or used >= 312:
            break
        count = lambda s: sum(len(t['records']) for t in s['trajectories'].values())
        previous = {k for k,t in before['trajectories'].items() if t['terminal']}
        if len(previous) == 72:
            break
        # Each subprocess retains the existing frozen stop/restore policy.
        code = subprocess.call([sys.executable, str(Path(__file__).with_name('run_dev_hybrid.py')),
                                'resume', '--max-calls', str(312-used)])
        after = runner.read(runner.OUT / 'state.json')
        used += count(after)-count(before)
        new = {k:t for k,t in after['trajectories'].items() if t['terminal'] and k not in previous}
        errors = {k:t for k,t in new.items() if t['terminal']=='tool_environment'}
        permitted = bool(errors) and all(reviewed_stop(k,t) for k,t in errors.items())
        runner.save(journal / f'session-{session}.json', dict(returncode=code, new_calls=used,
                    new_terminal=list(new), reviewed_stop_only=permitted, restore=after['restore']))
        if code or after.get('inflight') or after['restore']['status'] != 'pass':
            raise RuntimeError('Runner/restore interrupted; retained, no automatic retry')
        if interrupted or (runner.OUT / 'STOP').exists():
            break
        if not new or (errors and not permitted):
            print('STOP: no progress or unreviewed environment/disagreement. All verdicts retained.')
            break
        if permitted:
            print('Reviewed exact candidate stop: retain E, continue next trajectory.', flush=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('report_dev_hybrid.py'))], check=True)


if __name__ == '__main__':
    main()
