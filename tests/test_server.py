from __future__ import annotations

import json
from pathlib import Path

from foresight.server import public, summarize

SAMPLE = Path(__file__).parent.parent / "web" / "src" / "sample.json"


def test_summary_counts() -> None:
    events = [
        {"t": 1, "type": "call", "tool": "read_file", "ms": 10},
        {"t": 2, "type": "hit", "tool": "read_file", "saved_ms": 12.5},
        {"t": 3, "type": "miss", "tool": "search_code"},
        {"t": 4, "type": "wasted", "tool": "read_file", "ms": 4},
        {"t": 5, "type": "width", "width": 2},
    ]
    s = summarize(events)
    assert (s["calls"], s["hits"], s["misses"], s["saved_ms"], s["wasted_ms"]) == (2, 1, 1, 12.5, 4)
    assert s["hit_rate"] == 0.5 and s["width"] == 2
    assert s["tools"]["read_file"] == {"call": 1, "hit": 1}


def test_empty_session_has_no_rate() -> None:
    assert summarize([])["hit_rate"] is None


def test_arguments_are_never_served() -> None:
    assert public({"type": "call", "arguments": {"path": "secret"}}) == {"type": "call"}


def test_the_page_sample_summarizes() -> None:
    events = json.loads(SAMPLE.read_text())["events"]
    assert summarize(events)["calls"] == 73
