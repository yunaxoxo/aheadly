"""Session events as JSON lines, for the cockpit and for replay. Finished.

Every event has ``t`` (milliseconds since the session started, monotonic) and
``type``. Types and their fields:

==============  ==========================================================
``call``        a tools/call answered by the server: ``tool``, ``ms``
``hit``         answered from a finished speculation: ``tool``, ``saved_ms``
``wait_hit``    answered from one still in flight: ``tool``, ``saved_ms``
``miss``        nothing speculated for it: ``tool``
``speculate``   a speculation launched: ``tool``, ``id``
``wasted``      a speculation finished or was cancelled unused: ``tool``, ``ms``
``cancel``      a speculation cancelled: ``id``, ``reason``
``epoch``       a mutating call advanced the epoch: ``tool``, ``epoch``, ``dropped``
``width``       K changed: ``width``
``passthrough`` acceleration disabled: ``reason``
==============  ==========================================================
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import IO, Any


class Telemetry:
    def __init__(self, path: Path | None = None) -> None:
        self._start = time.monotonic_ns()
        self._file: IO[str] | None = path.open("a", buffering=1) if path else None

    def now_ms(self) -> float:
        return (time.monotonic_ns() - self._start) / 1e6

    def emit(self, type: str, **fields: Any) -> None:  # noqa: A002
        if self._file is None:
            return
        event = {"t": round(self.now_ms(), 3), "type": type, **fields}
        self._file.write(json.dumps(event, separators=(",", ":")) + "\n")

    def close(self) -> None:
        if self._file is not None:
            self._file.close()


def read_events(path: Path) -> list[dict[str, Any]]:
    """Every well-formed event in a trace file; a torn last line is skipped."""
    events = []
    for line in path.read_text().splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events
