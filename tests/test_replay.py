"""Replay (foresight/replay.py) over the bundled synthetic session."""

from __future__ import annotations

from pathlib import Path

from foresight.policy import Policy
from foresight.replay import load_calls, replay
from tests.helpers import call_or_skip

SESSION = Path(__file__).parent.parent / "traces" / "agent-session.jsonl"
READS = Policy(frozenset({"read_file", "search_code", "list_directory"}))


def test_the_bundled_session_loads() -> None:
    calls = load_calls(SESSION)
    assert len(calls) == 73
    assert calls[0].tool == "list_directory" and calls[0].arguments == {"path": "src"}
    assert all(a.t_ms < b.t_ms for a, b in zip(calls, calls[1:], strict=False))


def test_outcomes_partition_the_calls() -> None:
    r = call_or_skip(replay, load_calls(SESSION), READS)
    assert r.hits + r.wait_hits + r.misses + r.writes == r.calls == 73
    assert r.writes == 20  # 10 edit_file + 10 run_tests in the bundled session


def test_no_allowlist_changes_nothing() -> None:
    r = call_or_skip(replay, load_calls(SESSION), Policy())
    assert (r.hits, r.wait_hits, r.speculations, r.wasted, r.wasted_ms) == (0, 0, 0, 0, 0.0)
    assert (r.accelerated_p50_ms, r.accelerated_p99_ms) == (r.baseline_p50_ms, r.baseline_p99_ms)


def test_replay_is_deterministic() -> None:
    calls = load_calls(SESSION)
    assert call_or_skip(replay, calls, READS) == replay(calls, READS)
