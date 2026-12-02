"""Shared test helpers."""

from __future__ import annotations

import pytest

from foresight.errors import stub_name


def call_or_skip(fn, *args, **kwargs):
    """Call a hand-written function; skip the test if it is still a stub.

    ``pytest -ra`` then lists every skip with the stub it waits for.
    """
    try:
        return fn(*args, **kwargs)
    except BaseException as exc:
        stub = stub_name(exc)
        if stub is not None:
            pytest.skip(f"stub: {stub}")
        raise
