"""Opt-in origin-only diagnostic scope; no prefix chosen or removed by client."""
from .bgp_rule_edit import apply as literal_apply
from .bgp_coverage_advisory import nonorigin_signature
from .bgp_plan import PlanError

VERSION = 'bgp-origin-only-adaptation-v1'


class OriginScopeError(PlanError):
    pass


def apply(source, wire):
    candidate = literal_apply(source, wire)
    if any(action['op'] != 'set_originate' for action in wire['actions']):
        raise OriginScopeError('Origin-only stage accepts set_originate operations only')
    if nonorigin_signature(source) != nonorigin_signature(candidate):
        raise OriginScopeError('Protected ASN/peer/policy decisions changed')
    return candidate
