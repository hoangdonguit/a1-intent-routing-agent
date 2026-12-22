"""Structured A2 finding for a delivered path that deviates from the required path.

Pure and offline. Inputs are the verifier's own result (lab_ping_tester `intent.path`
errors: expected and captured node lists) and the public topology. The finding names the
first router where the captured path leaves the required one, the router the path was
required to enter next, the router it entered instead, and the address of the required
next router on each shared link. It does not read any reference or oracle configuration
and does not write the route; the model must still edit its own candidate.
"""
from .static_next_hop_feedback import _links

VERSION = 'path-deviation-feedback-v1'


def _first_deviation(expected, observed):
    for i in range(1, min(len(expected), len(observed))):
        if expected[i] != observed[i]:
            return i
    return None


def findings(result, topology):
    routers = {n.name for n in topology.nodes if n.kind == 'router'}
    seen, out = set(), []
    for error in result.get('errors', []):
        if error.get('tool') != 'lab_ping_tester' or error.get('property') != 'intent.path':
            continue
        expected, observed = error.get('expected'), error.get('observed')
        if not (isinstance(expected, list) and isinstance(observed, list) and observed
                and all(isinstance(x, str) for x in expected + observed)):
            continue
        i = _first_deviation(expected, observed)
        if i is None:
            continue
        device = expected[i - 1]
        if device not in routers or expected[i] not in routers:
            continue
        key = (device, expected[i], observed[i])
        if key in seen:
            continue
        seen.add(key)
        out.append({'tool': 'path_deviation', 'device': device, 'property': 'next_router',
                    'expected': expected[i], 'observed': observed[i],
                    'detail': {'required_path': expected, 'captured_path': observed,
                               'required_next_router_addresses': [
                                   {'interface': r['interface'], 'address': r['neighbor_address']}
                                   for r in _links(topology, device) if r['neighbor'] == expected[i]],
                               'note': 'route entries on this device that lead toward the destination '
                                       'must use the required next router as next hop'}})
    return out
