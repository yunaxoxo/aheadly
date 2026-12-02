"""Canonical form of a tool call. ``canonical_key`` is yours to write; ``target_id`` is finished.

Two calls that mean the same thing must produce the same key, or the
speculation table can never hit; two calls that mean different things must
produce different keys, or the table serves a wrong answer.

Acceptance tests: ``tests/test_canon.py``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping

JsonValue = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]


def canonical_key(tool: str, arguments: Mapping[str, JsonValue] | None) -> str:
    """One string per distinct call.

    Contract:

    * Equal for calls whose arguments differ only in object key order or in
      insignificant whitespace of the JSON they arrived in.
    * Different whenever the tool or any argument value differs, including
      ``1`` vs ``1.0`` vs ``"1"`` vs ``True``, and list order.
    * ``None`` arguments and ``{}`` are the same call.
    * The tool name is part of the key, unambiguously: no choice of tool name
      and arguments can make two different calls collide by concatenation.
    * Deterministic across processes and Python versions (no ``hash()``).

    Hints: is ``json.dumps`` with the right options enough on its own? What does
    it do with ``True`` vs ``1`` as *values*, and with non-ASCII strings? How do you
    join the tool name and the arguments so a name containing your separator
    cannot forge a collision?
    """
    raise NotImplementedError("foresight/canon.py: canonical_key")


def target_id(key: str) -> int:
    """The 64-bit id the Rust predictor uses for a canonical key (BLAKE2b, 8 bytes, big-endian)."""
    return int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "big")
