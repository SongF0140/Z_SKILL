"""Validate a saved UART transcript without connecting to any hardware."""

import argparse
import hashlib
import json
from pathlib import Path

REQUESTS = ["a55a2a035a04", "a55a2a035a05", "a55a2b033f53"]
EXPECTED = [b"ACK 42 1\n", b"", b"ACK 43 0\n"]


def inspect_trace(events, window=100):
    if type(window) is not int or window < 1:
        raise ValueError("invalid response window")
    stage = -1
    last = -1
    start = 0
    received = bytearray()
    for idx, event in enumerate(events):
        t = event["ms"]
        if type(t) is not int or t < 0 or t < last:
            raise ValueError("timestamps must be monotonic")
        last = t
        direction = event["dir"]
        if direction in ("tx", "end"):
            if stage >= 0 and (
                t - start < window
                or received.replace(b"\r\n", b"\n") != EXPECTED[stage]
            ):
                raise ValueError(
                    f"step {stage + 1}: ACK or observation window mismatch"
                )
            stage += 1
            if direction == "end":
                if idx != len(events) - 1 or stage != 3 or "hex" in event:
                    raise ValueError("early end or trailing data")
                return {
                    "verified": "transcript only",
                    "frames": 3,
                    "replies": 2,
                    "window_ms": window,
                }
            if stage >= 3 or bytes.fromhex(event["hex"]) != bytes.fromhex(
                REQUESTS[stage]
            ):
                raise ValueError("unexpected test frame")
            received.clear()
            start = t
        elif direction == "rx" and stage >= 0 and t - start <= window:
            payload = bytes.fromhex(event["hex"])
            if not payload:
                raise ValueError("empty reply")
            received.extend(payload)
        else:
            raise ValueError("unknown direction or reply outside window")
    raise ValueError("missing end timestamp")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--window-ms", type=int, default=100)
    args = parser.parse_args()
    try:
        raw = args.transcript.read_bytes()
        report = inspect_trace(
            [json.loads(s) for s in raw.decode("utf-8-sig").splitlines()],
            args.window_ms,
        )
        report["sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit(str(exc)) from exc
