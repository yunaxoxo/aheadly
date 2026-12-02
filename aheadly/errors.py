"""Errors aheadly explains instead of crashing on."""

from __future__ import annotations


class AheadlyError(Exception):
    """Base class. The CLI prints the message and exits 1."""


class FenceError(AheadlyError):
    """An attempt to speculate a tool that is not on the allowlist. Always a bug in the caller."""

    def __init__(self, tool: str) -> None:
        super().__init__(f"refused to speculate {tool!r}: not on the allowlist")


class PolicyError(AheadlyError):
    pass


def is_rust_todo(exc: BaseException) -> bool:
    return type(exc).__name__ == "PanicException" and "not yet implemented" in str(exc)


def stub_name(exc: BaseException) -> str | None:
    """The stub an exception names, or None if it is not a stub."""
    if isinstance(exc, NotImplementedError):
        return str(exc) or "unnamed stub"
    if is_rust_todo(exc):
        return str(exc).removeprefix("not yet implemented: ")
    return None
