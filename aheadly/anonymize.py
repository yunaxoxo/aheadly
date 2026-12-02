"""Make a recorded session safe to publish. Finished.

Replay needs to know which calls were *the same call*, not what they said. So
every string inside ``arguments`` becomes ``"s:<hash>"``, a keyed BLAKE2b of the
string with a salt you keep private: equal strings stay equal, different ones
stay different, and nobody without the salt can test a guess. Tool names,
numbers, booleans, nulls, the shape of every argument, timings and event types
are kept, because they are what replay and the cockpit measure. Keys of
argument objects are kept too (they are the tool's parameter names, not data).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def _scrub(value: Any, salt: bytes) -> Any:
    if isinstance(value, str):
        return "s:" + hashlib.blake2b(value.encode(), key=salt, digest_size=8).hexdigest()
    if isinstance(value, list):
        return [_scrub(v, salt) for v in value]
    if isinstance(value, dict):
        return {k: _scrub(v, salt) for k, v in value.items()}
    return value


def anonymize(source: Path, target: Path, salt: bytes) -> int:
    """Write ``target`` from ``source``; returns the events written (torn lines are dropped)."""
    if not 16 <= len(salt) <= 64:
        raise ValueError("the salt must be 16 to 64 bytes")
    written = 0
    with source.open() as fin, target.open("w") as fout:
        for line in fin:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            if "arguments" in event:
                event["arguments"] = _scrub(event["arguments"], salt)
            for private in ("reason",):  # free text that may quote arguments
                event.pop(private, None)
            fout.write(json.dumps(event, separators=(",", ":")) + "\n")
            written += 1
    return written
