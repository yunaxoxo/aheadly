"""The accelerator (foresight/accelerator.py), against fakes for everything around it."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from foresight.accelerator import Accelerator
from foresight.breaker import WidthController
from foresight.errors import FenceError
from foresight.policy import Policy
from foresight.table import SpeculationTable
from foresight.telemetry import Telemetry
from tests.helpers import call_or_skip

POLICY = Policy(frozenset({"read_file", "search_code"}), max_width=2)


class FakeProxy:
    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.cancelled: list[str] = []

    def speculate(self, tool: str, arguments: dict[str, Any]) -> str:
        if not POLICY.is_speculable(tool):
            raise FenceError(tool)
        self.sent.append((tool, arguments))
        return f"foresight-{len(self.sent) - 1}"

    def cancel(self, request_id: str, reason: str) -> None:
        self.cancelled.append(request_id)


class EchoPredictor:
    """Predicts that the most recent call repeats."""

    def predict(self, history: list[int], k: int) -> list[tuple[int, int]]:
        return [(history[-1], 3)] if history and k else []

    def update(self, history: list[int], actual: int) -> None:
        pass


def call(rid: object, tool: str, **arguments: Any) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": rid,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }


def make() -> tuple[Accelerator, FakeProxy]:
    proxy = FakeProxy()
    accel = Accelerator(
        proxy, EchoPredictor(), SpeculationTable(), WidthController(2), POLICY, Telemetry()
    )
    return accel, proxy


def test_a_predicted_read_is_answered_from_the_table_with_the_clients_id() -> None:
    async def scenario() -> dict[str, Any] | None:
        accel, proxy = make()
        first = call(1, "read_file", path="a")
        assert await accel.on_tool_call(first) is None
        await accel.after_tool_call(first)
        assert proxy.sent == [("read_file", {"path": "a"})]
        accel.on_speculative_response(
            "foresight-0", {"jsonrpc": "2.0", "id": "foresight-0", "result": {"x": 1}}
        )
        return await accel.on_tool_call(call(2, "read_file", path="a"))

    answer = call_or_skip(asyncio.run, scenario())
    assert answer == {"jsonrpc": "2.0", "id": 2, "result": {"x": 1}}


def test_a_write_advances_the_epoch_and_cancels_in_flight_reads() -> None:
    async def scenario() -> FakeProxy:
        accel, proxy = make()
        first = call(1, "read_file", path="a")
        await accel.on_tool_call(first)
        await accel.after_tool_call(first)
        assert await accel.on_tool_call(call(2, "edit_file", path="a")) is None
        accel.on_speculative_response(
            "foresight-0", {"jsonrpc": "2.0", "id": "foresight-0", "result": {"stale": True}}
        )
        assert await accel.on_tool_call(call(3, "read_file", path="a")) is None
        return proxy

    proxy = call_or_skip(asyncio.run, scenario())
    assert proxy.cancelled == ["foresight-0"]


def test_writes_are_never_speculated() -> None:
    async def scenario() -> FakeProxy:
        accel, proxy = make()
        w = call(1, "edit_file", path="a")
        await accel.on_tool_call(w)
        await accel.after_tool_call(w)  # the echo predictor proposes edit_file again
        return proxy

    try:
        proxy = call_or_skip(asyncio.run, scenario())
    except FenceError:
        pytest.fail("the accelerator asked the proxy to speculate a write")
    assert proxy.sent == []
