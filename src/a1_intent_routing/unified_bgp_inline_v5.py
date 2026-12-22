"""V4 network/output contract with latest-attempt evidence alignment."""
from . import unified_bgp_inline_v4 as previous
from .repair_evidence import request as evidence_request
VERSION='unified-public-bgp-inline-v5-evidence-aligned'
WIRE_VERSION=previous.WIRE_VERSION
MODEL,MODEL_DIGEST,OPTIONS=previous.MODEL,previous.MODEL_DIGEST,previous.OPTIONS
schema,lower,view,materialize=previous.schema,previous.lower,previous.view,previous.materialize
initial,validation_errors,stop=previous.initial,previous.validation_errors,previous.stop
feedback_groups=previous.feedback_groups


def repair_request(initial,method,plan,last_text,result,guard,devices,bgp=True):
    if not bgp:return previous.repair_request(initial,method,plan,last_text,result,guard,devices,False)
    return evidence_request(initial,method,last_text,result,guard,feedback_groups,plan)
