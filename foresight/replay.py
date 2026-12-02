"""Offline replay of a recorded session. ``replay`` is yours to write; loading is finished.

A recorded session is a telemetry file written with ``--record-arguments``:
its ``call`` events carry ``tool``, ``arguments``, ``ms`` (server latency) and
``t`` (when the response arrived). Replay feeds those calls through your
predictor, table and width controller on a *simulated* clock, and reports what
acceleration would have saved and wasted. It is deterministic: the same file
and settings always give the same report.

Acceptance tests: ``tests/test_replay.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from foresight.policy import Policy
from foresight.telemetry import read_events


@dataclass(frozen=True)
class RecordedCall:
    t_ms: float
    """When the server's response arrived, in session time."""
    tool: str
    arguments: dict[str, Any]
    ms: float
    """Server latency of the call as recorded."""


@dataclass(frozen=True)
class ReplayReport:
    calls: int
    hits: int
    wait_hits: int
    misses: int
    """Allowlisted calls not served early."""
    writes: int
    """Calls to tools off the allowlist; each advances the epoch."""
    speculations: int
    wasted: int
    saved_ms: float
    wasted_ms: float
    baseline_p50_ms: float
    baseline_p99_ms: float
    accelerated_p50_ms: float
    accelerated_p99_ms: float


def load_calls(path: Path) -> list[RecordedCall]:
    """The recorded calls of a session, in order. Calls recorded without arguments are skipped."""
    calls = []
    for e in read_events(path):
        if e.get("type") == "call" and isinstance(e.get("arguments"), dict):
            calls.append(
                RecordedCall(float(e["t"]), str(e["tool"]), e["arguments"], float(e["ms"]))
            )
    return calls


def replay(calls: list[RecordedCall], policy: Policy) -> ReplayReport:
    """Simulate the session with acceleration on.

    Model to settle on paper first (and write down in your notes):

    * The client issues call ``i+1`` at ``t_i`` plus the think time the
      recording shows between them. Speculations launch when call ``i``
      completes and take the latency recorded for that key (the most recent
      recording of it so far; with none, assume what, and say so?).
    * A speculation that completes before the client asks is a ``hit`` (latency
      0); one still running is a ``wait_hit`` (the remaining time); a call never
      speculated is a ``miss`` (its recorded latency).
    * A non-allowlisted call advances the epoch exactly as the live proxy does.
    * Percentiles use the same definition as everywhere in foresight (state it).

    Contract: deterministic; ``hits + wait_hits + misses + writes == calls``; with an empty
    allowlist, accelerated latencies equal baseline ones and nothing is wasted.
    """
    raise NotImplementedError("foresight/replay.py: replay")
