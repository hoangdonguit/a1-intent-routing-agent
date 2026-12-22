"""Opt-in fresh BGP contract. No parent, topology solver or reference input.

The model chooses every ASN, peer and policy, plus one source per public host
LAN. This deliberately restricts origination to single-source host LANs; it is
not a general replacement for raw FRR or multi-origin BGP.
"""
from copy import deepcopy
from jsonschema import Draft202012Validator
from .bgp_plan import obj, schema as plan_schema, VERSION as PLAN_VERSION
from .bgp_inline_compiler_v3 import validate, render
from .bgp_host_source_choice import schema as source_schema

VERSION = 'bgp-fresh-host-source-v1'


def schema(routers, hosts):
    contract = deepcopy(plan_schema(routers))
    contract['properties']['version'] = {'enum': [VERSION]}
    device = contract['properties']['devices']['items']
    del device['properties']['originate']
    device['required'].remove('originate')
    contract['properties']['source_router_for_host_lan'] = source_schema(
        hosts, routers)['properties']['source_router_for_host_lan']
    contract['required'].append('source_router_for_host_lan')
    return contract


def materialize(wire, host_prefixes, base):
    """Transcribe supplied decisions; wrong network choices remain wrong.

    host_prefixes contains public LAN addresses, never attachment answers.
    base contains interface boilerplate. Neither is used to choose a source,
    peer, ASN or a policy. Missing peer lists remain empty.
    """
    Draft202012Validator(schema(base, host_prefixes)).validate(wire)
    plan = deepcopy(wire)
    plan['version'] = PLAN_VERSION
    sources = plan.pop('source_router_for_host_lan')
    for device in plan['devices']:
        device['originate'] = [prefix for host, prefix in host_prefixes.items()
                               if sources[host] == device['id']]
    validate(plan, set(base))
    return plan, render(plan, base)


def repair_payload(initial, method, latest_text, feedback):
    """Same fixed full-output contract on every retry, no error-derived schema.

    A1 sees its own previous output and literal FAIL only. This does not insert
    detailed errors, acceptance decisions, expected values or error counts.
    """
    if method not in ('A1', 'A2'):
        raise ValueError('B1 never receives repair feedback')
    request = deepcopy(initial)
    request['messages'] += [
        {'role': 'assistant', 'content': latest_text},
        {'role': 'user', 'content': 'FAIL' if method == 'A1' else feedback},
    ]
    return request
