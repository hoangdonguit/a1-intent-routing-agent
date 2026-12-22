"""Public necessary-condition transaction guard, never a network repair solver."""
import json
from .bgp_actions import apply
from .bgp_public_precheck import audit, PROFILE

VERSION = 'bgp-action-public-guard-v1'


class RejectedTransaction(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__('Complete transaction rejected by public necessary conditions')


class UnsupportedGuard(RuntimeError):
    pass


def stage(source, update, public, topology, profile=PROFILE):
    candidate = apply(source, update)
    report = audit(candidate, public, topology, profile=profile)
    if report['status'] == 'environment_error':
        raise UnsupportedGuard('Public profile/feature coverage unavailable')
    if report['status'] != 'pass':
        raise RejectedTransaction(report)
    return candidate, report


def feedback(method, report):
    if method not in ('A1', 'A2') or report.get('status') != 'fail':
        raise ValueError('Only observed public failures can produce repair feedback')
    if method == 'A1':
        return 'FAIL'
    rows = [{k: e.get(k) for k in ('device', 'property', 'expected', 'observed', 'object_ids')}
            for e in report['errors']]
    return json.dumps({'status': 'transaction_rejected', 'guard_version': VERSION,
                       'errors': rows}, ensure_ascii=False, separators=(',', ':'))
