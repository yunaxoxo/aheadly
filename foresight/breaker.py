"""Adaptive speculation width. **Both method bodies are yours to write.**

Width ``K`` is how many candidates the accelerator may speculate after each
call, from 0 to the policy's ``max_width``. Speculation that keeps missing
costs the downstream server real work for nothing, so ``K`` must fall when
precision falls, and must be able to rise again when the workload settles.

Acceptance tests: ``tests/test_breaker.py``.
"""

from __future__ import annotations

from typing import Literal

Outcome = Literal["hit", "miss", "wasted"]
"""``hit``: a speculation was served. ``miss``: the client asked for something
not speculated. ``wasted``: a speculation finished or was cancelled unused."""


class WidthController:
    def __init__(self, max_width: int, window: int = 32) -> None:
        """``window``: how many recent outcomes the controller considers."""
        if not 0 <= max_width <= 3 or window < 1:
            raise ValueError("max_width must be 0 to 3 and window at least 1")
        self.max_width = max_width
        self.window = window

    def record(self, outcome: Outcome, cost_ms: float = 0.0) -> None:
        """Account for one outcome. ``cost_ms`` is the server time a wasted speculation consumed."""
        raise NotImplementedError("foresight/breaker.py: record")

    def width(self) -> int:
        """The current ``K``.

        Contract: always in ``0..=max_width``; starts at ``max_width``; reaches 0
        within one window of nothing but ``miss``/``wasted``; never stays at 0
        forever (after a quiet period it probes with ``K = 1``); a full window of
        ``hit`` restores ``max_width``.

        Hints: is the signal precision (hits / speculations), waste per call, or
        both? What stops ``K`` from oscillating every call (hysteresis)?
        """
        raise NotImplementedError("foresight/breaker.py: width")
