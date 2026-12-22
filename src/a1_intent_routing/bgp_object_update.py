"""Fixed repair contract: model-selected objects, no topology or oracle access."""
from copy import deepcopy
from .bgp_plan import PlanError, obj, schema as plan_schema, validate

VERSION = 'bgp-object-update-v1'


def schema(devices):
    full = plan_schema(devices)
    device = full['properties']['devices']['items']
    policies = full['properties']['policies']
    return obj({
        'version': {'type': 'string', 'enum': [VERSION]},
        'replacement': {'anyOf': [full, {'type': 'null'}]},
        'device_updates': {'type': 'array', 'maxItems': len(devices), 'items': device},
        'policies': {'anyOf': [policies, {'type': 'null'}]},
    })


def apply(source, update, devices):
    """Replace explicit objects only; reject contradictory/invalid transactions."""
    from jsonschema import Draft202012Validator
    errors = list(Draft202012Validator(schema(devices)).iter_errors(update))
    if errors:
        raise PlanError(errors[0].message)
    if update['replacement'] is not None:
        if update['device_updates'] or update['policies'] is not None:
            raise PlanError('Replacement cannot be combined with object updates')
        candidate = deepcopy(update['replacement'])
    else:
        if source is None:
            raise PlanError('No valid parent: a complete replacement is required')
        validate(source, devices)
        candidate = deepcopy(source)
        rows = update['device_updates']
        if len({d['id'] for d in rows}) != len(rows):
            raise PlanError('Duplicate device update')
        by_id = {d['id']: deepcopy(d) for d in rows}
        candidate['devices'] = [by_id.get(d['id'], d) for d in candidate['devices']]
        if update['policies'] is not None:
            candidate['policies'] = deepcopy(update['policies'])
    validate(candidate, devices)
    return candidate
