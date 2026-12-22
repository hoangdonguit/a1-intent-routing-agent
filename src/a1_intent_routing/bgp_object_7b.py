"""Pinned 7B model for one paired object-repair diagnostic; same codec."""
from copy import deepcopy
from .unified_bgp_inline_v6 import OPTIONS as OLD_OPTIONS,view,validation_errors
VERSION='observed-bgp-object-repair-qwen25-7b-v1'
MODEL='qwen2.5:7b-instruct-q4_K_M'
MODEL_DIGEST='845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e'
OPTIONS=deepcopy(OLD_OPTIONS);OPTIONS['num_predict']=1536
