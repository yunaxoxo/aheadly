"""Decisions between the proxy and its parts. **The three method bodies are yours to write.**

The proxy (finished) calls these hooks; everything they need is injected:
the predictor (Rust), the speculation table, the width controller, the
policy, telemetry, and a handle to send speculative requests.

While any hook raises ``NotImplementedError``, the proxy disables
acceleration for the session and passes every message through unchanged, so
foresight is safe to run from day one.

Acceptance tests: ``tests/test_accelerator.py``.
"""

from __future__ import annotations

from typing import Any, Protocol

from foresight.breaker import WidthController
from foresight.policy import Policy
from foresight.table import Response, SpeculationTable
from foresight.telemetry import Telemetry

Request = dict[str, Any]
"""A JSON-RPC ``tools/call`` request from the client: ``params.name``, ``params.arguments``."""


class ProxyHandle(Protocol):
    """What the proxy lets the accelerator do. Both methods are finished."""

    def speculate(self, tool: str, arguments: dict[str, Any]) -> str:
        """Send a speculative ``tools/call`` to the server; returns its request id.

        Raises :class:`~foresight.errors.FenceError` for a tool not on the
        allowlist, whatever the caller believes: the fence is enforced here too.
        """
        ...

    def cancel(self, request_id: str, reason: str) -> None:
        """Send ``notifications/cancelled`` for a speculative request."""
        ...


class PredictorLike(Protocol):
    def predict(self, history: list[int], k: int) -> list[tuple[int, int]]: ...
    def update(self, history: list[int], actual: int) -> None: ...


class Accelerator:
    def __init__(
        self,
        proxy: ProxyHandle,
        predictor: PredictorLike,
        table: SpeculationTable,
        width: WidthController,
        policy: Policy,
        telemetry: Telemetry,
    ) -> None:
        self.proxy = proxy
        self.predictor = predictor
        self.table = table
        self.width = width
        self.policy = policy
        self.telemetry = telemetry
        self.history: list[int] = []
        """Target ids of recent calls, oldest first (``canon.target_id``)."""
        self.calls: dict[int, tuple[str, dict[str, Any]]] = {}
        """Target id -> the call it stands for, so a predicted id can be speculated."""

    async def on_tool_call(self, request: Request) -> Response | None:
        """The client sent ``tools/call``: return a response to answer now, or ``None`` to forward.

        Contract:

        * A returned response is the speculative response with its ``id``
          replaced by ``request["id"]``; payload bytes otherwise unchanged
          (exact output equivalence).
        * Never answer a call whose tool is not on the allowlist from the table.
        * If the tool is *not* on the allowlist (it may mutate), advance the
          epoch *before* returning ``None``, and cancel what was in flight.
        * Emit ``hit``, ``wait_hit`` or ``miss`` telemetry.
        """
        raise NotImplementedError("foresight/accelerator.py: on_tool_call")

    async def after_tool_call(self, request: Request) -> None:
        """Learn from the call and launch the next speculations.

        Contract: update the predictor with the call that actually happened;
        append it to the history; ask for ``self.width.width()`` candidates;
        speculate each one that is on the allowlist and that
        ``table.reserve`` accepts. Emit ``speculate`` telemetry.
        """
        raise NotImplementedError("foresight/accelerator.py: after_tool_call")

    def on_speculative_response(self, request_id: str, response: Response) -> None:
        """A speculative request finished. Store it (``table.fulfil``) or count it as waste."""
        raise NotImplementedError("foresight/accelerator.py: on_speculative_response")
