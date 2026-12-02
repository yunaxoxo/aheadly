"""The width controller (foresight/breaker.py)."""

from __future__ import annotations

from foresight.breaker import WidthController
from tests.helpers import call_or_skip


def test_starts_at_max() -> None:
    assert call_or_skip(WidthController(3).width) == 3


def test_falls_to_zero_under_waste() -> None:
    w = WidthController(3, window=16)
    for _ in range(16):
        call_or_skip(w.record, "wasted", 20.0)
        call_or_skip(w.record, "miss")
    assert w.width() == 0


def test_probes_again_after_a_quiet_period() -> None:
    w = WidthController(3, window=8)
    for _ in range(8):
        call_or_skip(w.record, "miss")
    seen = set()
    for _ in range(64):
        w.record("miss")
        seen.add(w.width())
    assert 1 in seen  # never stuck at 0


def test_recovers_after_a_window_of_hits() -> None:
    w = WidthController(2, window=8)
    for _ in range(8):
        call_or_skip(w.record, "miss")
    for _ in range(8):
        w.record("hit")
    assert w.width() == 2


def test_always_in_range() -> None:
    w = WidthController(1, window=4)
    for outcome in ["hit", "miss", "wasted"] * 20:
        call_or_skip(w.record, outcome, 5.0)
        assert 0 <= w.width() <= 1
