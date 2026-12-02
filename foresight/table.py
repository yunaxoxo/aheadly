"""The speculation table. **Every method body here is yours to write.**

The table remembers speculative calls by canonical key: in flight, or done
with a result. It has one job beyond a cache: never serve a result that a
committed mutating call may have made stale. Every mutating call advances the
**write epoch**, and nothing started in an older epoch is ever served.

Single-threaded: the proxy runs on one asyncio event loop, so methods need no
locks, but a speculation can finish at any ``await`` point between them.

Acceptance tests: ``tests/test_table.py``.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Literal

Response = dict[str, Any]
"""A JSON-RPC response object as the server sent it."""


@dataclass(frozen=True)
class Claim:
    """What the table has for a key the client just asked for."""

    kind: Literal["hit", "pending", "miss"]
    response: Response | None = None
    """For ``hit``: the stored response."""
    wait: asyncio.Future[Response | None] | None = None
    """For ``pending``: resolves to the response, or to ``None`` if the
    speculation is cancelled or invalidated before it finishes."""


class SpeculationTable:
    def __init__(self, capacity: int = 64) -> None:
        """At most ``capacity`` entries (in flight plus done). Choose your own fields."""
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity

    @property
    def epoch(self) -> int:
        """The current write epoch, starting at 0."""
        raise NotImplementedError("foresight/table.py: epoch")

    def reserve(self, key: str) -> bool:
        """Claim the right to launch a speculation for ``key`` in the current epoch.

        Returns ``False`` (launch nothing) if the key is already in flight or
        done in the current epoch: one worker per key (single flight). Returns
        ``False`` too when the table is full of in-flight entries.
        """
        raise NotImplementedError("foresight/table.py: reserve")

    def fulfil(self, key: str, epoch: int, response: Response) -> bool:
        """Store the result of a speculation launched in ``epoch``.

        Returns ``False`` and stores nothing if ``epoch`` is not the current
        epoch: the result may be stale. Wakes anyone waiting on the key either way
        (with the response if stored, else ``None``).
        """
        raise NotImplementedError("foresight/table.py: fulfil")

    def claim(self, key: str) -> Claim:
        """The client asked for ``key``: a stored result, an in-flight one, or nothing.

        A ``hit`` consumes the entry (a result is served at most once).
        """
        raise NotImplementedError("foresight/table.py: claim")

    def advance_epoch(self) -> list[str]:
        """A mutating call is about to be committed: drop everything.

        Returns the keys that were in flight, so the caller can cancel them.
        Waiters on those keys resolve to ``None``.

        Hint: why must this run *before* the mutating call is forwarded, not
        after its response arrives? Draw the interleaving that goes wrong.
        """
        raise NotImplementedError("foresight/table.py: advance_epoch")
