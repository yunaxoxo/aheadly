"""Canonical keys (foresight/canon.py)."""

from __future__ import annotations

import json

from hypothesis import given
from hypothesis import strategies as st

from foresight.canon import canonical_key
from tests.helpers import call_or_skip

JSON = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(), children, max_size=3)
    ),
    max_leaves=10,
)
ARGS = st.dictionaries(st.text(max_size=5), JSON, max_size=4)


@given(args=ARGS)
def test_key_order_and_whitespace_do_not_matter(args) -> None:
    reordered = dict(reversed(list(args.items())))
    round_tripped = json.loads(json.dumps(args, indent=3))
    k = call_or_skip(canonical_key, "read_file", args)
    assert k == canonical_key("read_file", reordered) == canonical_key("read_file", round_tripped)


def test_none_and_empty_are_the_same_call() -> None:
    assert call_or_skip(canonical_key, "list", None) == canonical_key("list", {})


def test_types_and_order_are_significant() -> None:
    keys = {
        call_or_skip(canonical_key, "t", {"a": v})
        for v in (1, 1.0, "1", True, [1, 2], [2, 1], None)
    }
    assert len(keys) == 7


def test_tool_name_cannot_forge_a_collision() -> None:
    a = call_or_skip(canonical_key, 'read_file{"path":', {})
    assert a != canonical_key("read_file", {"path": ""})
    assert canonical_key("ab", {"c": 1}) != canonical_key("a", {"bc": 1})
