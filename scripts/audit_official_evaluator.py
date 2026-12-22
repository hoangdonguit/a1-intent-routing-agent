"""Derive timestamps and remediation scope from immutable official artifacts. No tools/LLM."""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / 'runs/evaluation-official-structured-continuation-02'


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def relative(p):
    return str(Path(p).resolve().relative_to(ROOT))


def iso(timestamp):
    return dt.datetime.fromtimestamp(timestamp).astimezone().isoformat()


def summarize(out):
    out.mkdir(parents=True, exist_ok=False)
    inventory, attempts, scopes, details = [], [], [], []
    summaries = read(PRIMARY / 'results.json')
    for summary in summaries:
        name = f"{summary['case_id']}-{summary['method']}-{summary['repeat']}"
        directory = (PRIMARY / name).resolve()
        assert read(directory / 'summary.json') == summary
        records = [(Path(f), read(f)) for f in summary.get('rounds', [])]
        if summary['method'] == 'B0' and summary.get('evaluation'):
            records = [(directory / 'summary.json', {'repair_index': None, 'evaluation': summary['evaluation']})]
        for path, record in records:
            evaluation = record.get('evaluation', {})
            bf = next((r for r in evaluation.get('reports', []) if r.get('tool') == 'batfish_verifier'), None)
            if not bf:
                continue
            base = path.parent / ('verification' if summary['method'] == 'B0' else 'evaluation')
            report_path = base / 'batfish/report.json'
            assert report_path.is_file() and read(report_path)['status'] == bf['status']
            commands = sorted((base / 'lab').glob('*command.json'))
            preceding_times = [read(c).get('at') for c in commands if read(c).get('at')]
            errors = [c for c in bf.get('checks', []) if c['status'] == 'environment_error']
            text = json.dumps(errors)
            cause = ('connection_refused' if 'Connection refused' in text else
                     'parser_slash32_next_hop' if 'ip route 192.168.3.0/24 192.168.3.10/32 1' in text else
                     'parser_no_deterministic_med' if 'no bgp deterministic-med' in text else
                     'tool_disagreement' if evaluation.get('disagreements') else 'other' if evaluation['status'] == 'environment_error' else None)
            row = dict(case_id=summary['case_id'], method=summary['method'], repeat=summary['repeat'],
                repair_index=record.get('repair_index'), session=directory.parent.name,
                batfish_status=bf['status'], evaluation_status=evaluation['status'], cause=cause,
                last_lab_command_at=max(preceding_times) if preceding_times else None,
                batfish_report_mtime=iso(report_path.stat().st_mtime),
                record_mtime=iso(path.stat().st_mtime), timestamp_basis='lab command at (lower bound); Batfish report filesystem mtime (upper bound, not exact API timestamp)',
                record=relative(path), batfish_report=relative(report_path),
                snapshot_name=bf.get('snapshot_name'), batfish_queries=len(list((base / 'batfish').glob('routes-*.json'))))
            attempts.append(row)
            if evaluation['status'] == 'environment_error':
                inventory.append(row)
                reports = {r['tool']:r for r in evaluation['reports']}
                details.append(dict(trial=name, **row, tool_statuses={k:r['status'] for k,r in reports.items()},
                    affected_environment_checks=errors, disagreements=evaluation.get('disagreements', []),
                    coexisting_lab_failures=[c for c in reports.get('lab_ping_tester', {}).get('checks', []) if c['status'] == 'fail']))
        if summary['status'] == 'environment_error':
            row = inventory[-1]
            assert row['case_id'] == summary['case_id'] and row['method'] == summary['method'] and row['repeat'] == summary['repeat']
            repair = summary.get('repair_count')
            action = 'candidate_regrade_only_complete_B0_or_B1' if summary['method'] in ('B0', 'B1') else 'candidate_regrade_diagnostic_then_full_trajectory_only_if_explicitly_authorized'
            scopes.append(dict(trial=name, method=summary['method'], cause=row['cause'], terminal_repair_index=repair,
                ungenerated_repairs=0 if summary['method'] in ('B0', 'B1') else 5-repair,
                action=action, source_candidate=relative(directory / 'candidate') if summary['method'] == 'B0' else relative(Path(summary['rounds'][-1]).parent / 'candidate'),
                primary_status='environment_error', original_summary=relative(directory / 'summary.json')))
    counts = collections.Counter(x['cause'] for x in inventory)
    assert counts == {'connection_refused': 76, 'parser_slash32_next_hop': 3, 'parser_no_deterministic_med': 3, 'tool_disagreement': 3}
    sessions = []
    for session in sorted({a['session'] for a in attempts}):
        rows = sorted((a for a in attempts if a['session'] == session), key=lambda a:a['batfish_report_mtime'])
        success = [a for a in rows if a['batfish_queries'] and a['batfish_status'] in ('pass','fail','environment_error') and a['cause'] != 'connection_refused']
        refused = [a for a in rows if a['cause'] == 'connection_refused']
        sessions.append(dict(session=session, attempts=len(rows), connection_refused=len(refused),
            last_successful_query_attempt=success[-1] if success else None,
            first_connection_refused=refused[0] if refused else None,
            first_attempt=rows[0], last_attempt=rows[-1]))
    for name, data in [('attempts.csv', attempts), ('environment-errors.csv', inventory), ('supplement-scope.csv', scopes)]:
        with (out/name).open('w') as f:
            w=csv.DictWriter(f, fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    (out/'sessions.json').write_text(json.dumps(sessions, ensure_ascii=False, indent=2)+'\n')
    (out/'environment-details.json').write_text(json.dumps(details, ensure_ascii=False, indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps({'primary_results_sha256':sha(PRIMARY/'results.json'), 'counts':dict(counts),
        'supplement_actions':dict(collections.Counter(x['action'] for x in scopes)),
        'by_cause_method':{c:dict(collections.Counter(x['method'] for x in scopes if x['cause']==c)) for c in counts},
        'missing_future_repairs':sum(x['ungenerated_repairs'] for x in scopes)}, indent=2)+'\n')
    print(json.dumps(sessions, ensure_ascii=False, indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();summarize(a.out)
