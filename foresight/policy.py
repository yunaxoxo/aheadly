"""Which tools may run speculatively. Finished.

The fence is an **allowlist the user writes**. A server's ``readOnlyHint``
annotation is only a suggestion printed to standard error: annotations come
from the server and are not trusted to decide what runs without being asked.

Policy file (TOML)::

    [speculate]
    allow = ["read_file", "search_code", "list_directory"]
    max_width = 3
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from foresight.errors import PolicyError

MAX_WIDTH_LIMIT = 3


@dataclass(frozen=True)
class Policy:
    allow: frozenset[str] = field(default_factory=frozenset)
    max_width: int = MAX_WIDTH_LIMIT

    def __post_init__(self) -> None:
        if not 0 <= self.max_width <= MAX_WIDTH_LIMIT:
            raise PolicyError(f"max_width must be between 0 and {MAX_WIDTH_LIMIT}")

    def is_speculable(self, tool: str) -> bool:
        return tool in self.allow

    @classmethod
    def load(cls, path: Path | None) -> Policy:
        """No file means an empty allowlist: foresight then only passes traffic through."""
        if path is None:
            return cls()
        try:
            data = tomllib.loads(path.read_text())
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise PolicyError(f"cannot read policy {path}: {exc}") from exc
        section = data.get("speculate", {})
        allow = section.get("allow", [])
        if not isinstance(allow, list) or not all(isinstance(t, str) for t in allow):
            raise PolicyError("speculate.allow must be a list of tool names")
        return cls(frozenset(allow), int(section.get("max_width", MAX_WIDTH_LIMIT)))


def suggestions(tools: Iterable[Mapping[str, object]], policy: Policy) -> list[str]:
    """Tools a server marks ``readOnlyHint: true`` that the allowlist does not yet contain."""
    out = []
    for tool in tools:
        annotations = tool.get("annotations")
        name = tool.get("name")
        if (
            isinstance(name, str)
            and isinstance(annotations, Mapping)
            and annotations.get("readOnlyHint") is True
            and not policy.is_speculable(name)
        ):
            out.append(name)
    return sorted(out)
