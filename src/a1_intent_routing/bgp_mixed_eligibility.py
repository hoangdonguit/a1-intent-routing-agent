"""Repair proven native failures alongside known coverage; never change grading."""
from copy import deepcopy
from pathlib import Path
from .bgp_object_controller import repair_payload as original_payload, terminal as original_terminal

VERSION = 'bgp-object-mixed-coverage-v2'
TOOLS = {'syntax_checker', 'protocol_scope', 'lab_ping_tester',
         'batfish_verifier', 'bgp_export_tester'}


def eligibility(evaluation):
    def no(reason):
        return {'eligible': False, 'reason': reason, 'errors': []}
    if evaluation.get('status') != 'environment_error':
        return no('not_mixed_environment_status')
    reports = evaluation.get('reports', [])
    by_tool = {r.get('tool'): r for r in reports}
    if set(by_tool) != TOOLS or len(reports) != len(TOOLS):
        return no('missing_or_duplicate_tool')
    if evaluation.get('disagreements'):
        return no('tool_disagreement')
    for name, report in by_tool.items():
        if report.get('status') not in ('pass', 'fail', 'environment_error'):
            return no('unknown_tool_status')
        if name != 'batfish_verifier' and (report.get('status') == 'environment_error' or report.get('unsupported')):
            return no('other_environment_or_coverage')
    if any(by_tool[t].get('status') != 'pass' for t in ('syntax_checker', 'protocol_scope')):
        return no('syntax_or_scope_not_pass')
    bf = by_tool['batfish_verifier']
    gaps = [e for e in bf.get('errors', []) if e.get('status') == 'environment_error']
    unsupported = bf.get('unsupported', [])
    if (bf.get('status') != 'environment_error' or len(gaps) != 1
            or gaps[0].get('property') != 'bgp_origination_coverage'
            or len(unsupported) != 1
            or not unsupported[0].startswith('Transit/nonconnected network origination:')):
        return no('not_known_origination_coverage_only')
    all_env = [e for r in reports for e in r.get('errors', []) if e.get('status') == 'environment_error']
    if len(all_env) != 1:
        return no('additional_environment_error')
    if not gaps[0].get('observed') or not gaps[0].get('evidence'):
        return no('coverage_evidence_missing')
    if not all(Path(p).is_file() for p in gaps[0]['evidence']):
        return no('coverage_artifact_missing')
    proven = []
    for name in ('lab_ping_tester', 'bgp_export_tester'):
        report = by_tool[name]
        if report['status'] != 'fail':
            continue
        checks = {(c.get('device'), c.get('property')): c
                  for c in report.get('checks', []) if c.get('status') == 'fail'}
        for error in report.get('errors', []):
            if error.get('status') != 'fail':
                continue
            check = checks.get((error.get('device'), error.get('property')))
            if check is None:
                continue
            paths = check.get('evidence', [])
            if not paths or not all(Path(p).is_file() for p in paths):
                continue
            proven.append(dict(deepcopy(error), tool=name))
    if not proven:
        return no('no_evidenced_native_candidate_failure')
    return {'eligible': True, 'reason': 'known_coverage_with_native_failure', 'errors': proven}


def terminal(method, index, evaluation, candidate_hash, seen, max_repairs=5):
    decision = eligibility(evaluation)
    if method != 'B1' and decision['eligible']:
        # This copy controls continuation only; the original verdict stays E.
        view = dict(evaluation, status='fail')
        return original_terminal(method, index, view, candidate_hash, seen, max_repairs)
    return original_terminal(method, index, evaluation, candidate_hash, seen, max_repairs)


def repair_payload(initial_payload, history, method, devices):
    sanitized = deepcopy(history)
    for turn in sanitized:
        decision = eligibility(turn['evaluation'])
        if turn['evaluation'].get('status') == 'environment_error':
            if not decision['eligible']:
                raise ValueError('Environment-only/outage/parser failures are not repairable')
            # Exclude uncertain Batfish predictions and coverage from FAIL feedback.
            turn['evaluation'] = {'status': 'fail', 'errors': decision['errors']}
    return original_payload(initial_payload, sanitized, method, devices)
