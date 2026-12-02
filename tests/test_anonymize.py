from __future__ import annotations

import json
from pathlib import Path

import pytest

from foresight.anonymize import anonymize
from foresight.replay import load_calls

SESSION = Path(__file__).parent.parent / "traces" / "agent-session.jsonl"
SALT = b"0123456789abcdef-test-salt"


def test_equal_strings_stay_equal_and_nothing_readable_survives(tmp_path):
    out = tmp_path / "anon.jsonl"
    assert anonymize(SESSION, out, SALT) == 73
    before, after = load_calls(SESSION), load_calls(out)
    assert [c.tool for c in before] == [c.tool for c in after]
    assert [c.ms for c in before] == [c.ms for c in after]

    def same(calls):
        return [[i for i, d in enumerate(calls) if d.arguments == c.arguments] for c in calls]

    assert same(before) == same(after), "which calls were identical must survive"
    assert "parser.rs" not in out.read_text()
    assert json.loads(out.read_text().splitlines()[0])["arguments"]["path"].startswith("s:")


def test_another_salt_gives_other_hashes(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    anonymize(SESSION, a, SALT)
    anonymize(SESSION, b, SALT[::-1])
    assert a.read_text() != b.read_text()


def test_a_short_salt_is_refused(tmp_path):
    with pytest.raises(ValueError):
        anonymize(SESSION, tmp_path / "x.jsonl", b"short")
