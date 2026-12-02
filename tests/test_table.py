"""The speculation table (foresight/table.py)."""

from __future__ import annotations

import asyncio

from foresight.table import SpeculationTable
from tests.helpers import call_or_skip

R = {"jsonrpc": "2.0", "id": "foresight-0", "result": {"content": []}}


def test_single_flight() -> None:
    t = SpeculationTable()
    assert call_or_skip(t.reserve, "k") is True
    assert t.reserve("k") is False


def test_hit_is_served_once() -> None:
    t = SpeculationTable()
    call_or_skip(t.reserve, "k")
    assert call_or_skip(t.fulfil, "k", t.epoch, R) is True
    assert t.claim("k").kind == "hit"
    assert t.claim("k").kind == "miss"


def test_stale_results_are_never_served() -> None:
    t = SpeculationTable()
    call_or_skip(t.reserve, "k")
    launched = t.epoch
    assert call_or_skip(t.advance_epoch) == ["k"]
    assert t.fulfil("k", launched, R) is False
    assert t.claim("k").kind == "miss"


def test_pending_resolves_to_the_response_or_none() -> None:
    async def scenario() -> tuple[object, object]:
        t = SpeculationTable()
        call_or_skip(t.reserve, "a")
        call_or_skip(t.reserve, "b")
        wait_a, wait_b = t.claim("a").wait, t.claim("b").wait
        assert wait_a is not None and wait_b is not None
        t.fulfil("a", t.epoch, R)
        t.advance_epoch()
        return await wait_a, await wait_b

    assert asyncio.run(scenario()) == (R, None)


def test_capacity_bounds_in_flight_entries() -> None:
    t = SpeculationTable(capacity=2)
    assert [call_or_skip(t.reserve, k) for k in "abc"] == [True, True, False]
