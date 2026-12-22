"""Continuation entry point for the v9 run: same wiring, longer total generation deadline.

Why: with Qwen2.5-14B (partly CPU, ~1-3 tokens/s on this laptop) an eBGP repair call hit the 1800 s total deadline
(`runs/fresh-choice-dev-v9-20261211-01/trials/dev_ebgp_prefix_01--A2--0/round-1`, status environment_error / operation_blocked).
The raised deadline applies only to calls started after this entry point is used; the interrupted trajectory stays environment_error.
The locked runner and its hashed files are only imported (this file is new and not part of the sealed inventory).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'ops'), str(ROOT / 'scripts')]
import run_fresh_choice_dev_v2 as runner
import run_fresh_choice_dev_v9 as base
from a1_intent_routing.ollama_stream import StreamingClient

DEADLINE_SECONDS = 5400


class LongDeadlineClient(StreamingClient):
    def chat_once(self, payload, timeout, raw_path):
        return super().chat_once(payload, max(timeout, DEADLINE_SECONDS), raw_path)


def main():
    runner.StreamingClient = LongDeadlineClient
    base.main()


if __name__ == '__main__':
    main()
