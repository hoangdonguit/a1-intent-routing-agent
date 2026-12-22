"""Opt-in dev contract. Rendering preserves choices; grading stays independent."""
from copy import deepcopy
import json
from jsonschema import Draft202012Validator
from .bgp_plan import schema as plan_schema, obj, semantic_digest, digest, unique_json
from .bgp_inline_compiler_v3 import validate, render
from .bgp_prefix_edit import schema as edit_schema, apply

VERSION = 'dev-hybrid-plan-or-edit-v1'
MODEL = 'qwen2.5:7b-instruct-q4_K_M'
MODEL_DIGEST = '845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e'
OPTIONS = dict(num_ctx=12288, num_predict=3072, temperature=0, seed=539,
               top_k=40, top_p=0.9, repeat_penalty=1.0)
PROMPT = ('Return JSON only. Select the BGP decisions from the public intent, topology and base. '
          'The client preserves public interface/address configuration and renders your decisions. '
          'It never fills missing peers, moves originated prefixes, changes ASNs or repairs policies. '
          'Use the full BGP plan for initial generation. On repair return a complete plan or literal '
          'edits against the latest valid plan. Stable IDs identify peers/policies/rules. '
          'Policy rules are ordered, first matching prefix decides; default is explicit. '
          'An unattached policy does not enforce filtering. Do not add static routes. '
          'A coverage advisory describes a tool limitation, not invalid FRR. Preserve intent when '
          'choosing an equivalent supported representation; never remove required behavior merely '
          'to satisfy a tool. Avoid repeating a failed candidate.')


def schema(devices, repair=False):
    plan = plan_schema(devices)
    plan['properties']['policies']['maxItems'] = 64
    if not repair:
        return plan
    return {'oneOf': [obj({'kind': {'enum': ['plan']}, 'plan': plan}),
                      obj({'kind': {'enum': ['edits']}, 'edits': edit_schema(devices)})]}


def materialize(wire, devices, base, parent=None, repair=False):
    Draft202012Validator(schema(devices, repair)).validate(wire)
    if repair:
        if wire['kind'] == 'edits':
            if parent is None:
                raise ValueError('No valid parent: return a full plan')
            plan = apply(parent, wire['edits'])
        else:
            plan = deepcopy(wire['plan'])
    else:
        plan = deepcopy(wire)
    validate(plan, set(devices))
    return plan, render(plan, base)


def feedback(method, result, plan=None, topology=None):
    if method == 'A1':
        return 'FAIL'
    if method != 'A2':
        raise ValueError('B1 receives no feedback')
    # Stable, bounded root findings; never send an oracle or reference config.
    from .bgp_mixed_eligibility import eligibility
    mixed = eligibility(result)
    findings = mixed['errors'] if mixed['eligible'] else result.get('errors', [])
    errors = []
    seen = set()
    for error in findings:
        key = (error.get('tool'), error.get('device'), error.get('property'))
        if key in seen:
            continue
        seen.add(key)
        errors.append({k: error[k] for k in ('tool', 'device', 'property', 'expected', 'observed') if k in error})
        if len(errors) == 8:
            break
    value = {'status': result['status'], 'errors': errors}
    if plan is not None and topology is not None:
        from .bgp_origin_witness import build_witness
        try:
            value['coverage_advisory'] = build_witness(plan, topology, result)
        except (ValueError, KeyError, TypeError):
            pass
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def repair_payload(initial, method, latest_text, result, plan, topology, bgp):
    request = deepcopy(initial)
    if bgp:
        request['format'] = schema({d['id'] for d in plan['devices']} if plan else
                                   {n.name for n in topology.nodes if n.kind == 'router'}, True)
    # Fixed latest-attempt history. No error-derived schema or adaptive settings.
    own_output = (json.dumps({'latest_output': latest_text, 'current_plan': plan}, ensure_ascii=False,
                            separators=(',', ':')) if bgp else latest_text)
    request['messages'] += [{'role': 'assistant', 'content': own_output},
                            {'role': 'user', 'content': feedback(method, result, plan, topology)}]
    return request


def candidate_hash(plan, configs):
    return semantic_digest(plan) if plan else digest(configs)


def continuation(method, round_index, result, repeated):
    if result['status'] == 'pass':
        return 'initial_pass' if round_index == 0 else 'repaired_pass'
    if repeated:
        return 'stagnated'
    if result['status'] == 'environment_error':
        # Only a proved coverage advisory permits another model attempt.
        if not result.get('repairable_coverage', False):
            return 'tool_environment'
    if method == 'B1':
        return 'one_pass_complete'
    return 'budget_exhausted' if round_index == 5 else None
