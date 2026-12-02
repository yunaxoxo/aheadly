from __future__ import annotations

from pathlib import Path

import pytest

from foresight.errors import PolicyError
from foresight.policy import Policy, suggestions


def test_no_file_means_nothing_is_speculable() -> None:
    assert not Policy.load(None).is_speculable("read_file")


def test_allowlist(tmp_path: Path) -> None:
    f = tmp_path / "p.toml"
    f.write_text('[speculate]\nallow = ["read_file"]\nmax_width = 2\n')
    p = Policy.load(f)
    assert p.is_speculable("read_file") and not p.is_speculable("edit_file")
    assert p.max_width == 2


@pytest.mark.parametrize(
    "body", ['[speculate]\nallow = "read_file"\n', "[speculate]\nmax_width = 4\n", "x ="]
)
def test_bad_policies_are_errors(tmp_path: Path, body: str) -> None:
    f = tmp_path / "p.toml"
    f.write_text(body)
    with pytest.raises(PolicyError):
        Policy.load(f)


def test_hints_never_extend_the_allowlist() -> None:
    tools = [
        {"name": "read_file", "annotations": {"readOnlyHint": True}},
        {"name": "rm", "annotations": {"readOnlyHint": False}},
        {"name": "grep", "annotations": {"readOnlyHint": True}},
    ]
    p = Policy(frozenset({"read_file"}))
    assert suggestions(tools, p) == ["grep"]
    assert not p.is_speculable("grep")
