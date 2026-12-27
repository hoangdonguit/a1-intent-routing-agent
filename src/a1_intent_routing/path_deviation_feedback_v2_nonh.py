"""Ablation of path_deviation_feedback_v2: the same findings without the topology join to the next hop.

Removes expected.out_interface and expected.next_hop_address (the neighbor address on the link toward the required next
node). Everything else is kept: the deviating router, the required next node, required/observed paths, the node used,
the candidate's own static routes for the destination and OSPF costs. The model must derive the next-hop address itself
(router_links in the initial payload still lists the links). Pure and offline; the v2 module is imported, not changed.
"""
from . import path_deviation_feedback_v2 as base

VERSION = 'path-deviation-feedback-v2-no-next-hop'
DROPPED = ('out_interface', 'next_hop_address')


def findings(configs, topology, result, limit=3):
    out = base.findings(configs, topology, result, limit)
    for item in out:
        for key in DROPPED:
            item['expected'].pop(key, None)
    return out
