"""The cockpit's local JSON API and static page. Standard library only. Finished.

Reads one telemetry file (``foresight proxy --trace FILE``) and summarizes it;
the page polls while a session runs. GET-only, loopback ``Host`` names only on
a loopback bind, no request logging. Tool arguments are never served, even if
the file recorded them.
"""

from __future__ import annotations

import contextlib
import json
import mimetypes
import sys
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from foresight import __version__
from foresight.telemetry import read_events

STATIC = Path(__file__).parent / "ui" / "static"
LOOPBACK = {"127.0.0.1", "localhost", "[::1]"}
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
SERVED = ("hit", "wait_hit")


def summarize(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Totals over a whole session: plain counting, no windows."""
    kinds = Counter(e.get("type") for e in events)
    served = sum(kinds[k] for k in SERVED)
    asked = served + kinds["miss"]
    tools: dict[str, Counter[str]] = defaultdict(Counter)
    for e in events:
        if "tool" in e and e.get("type") in (*SERVED, "miss", "call"):
            tools[str(e["tool"])][str(e["type"])] += 1
    widths = [e["width"] for e in events if e.get("type") == "width"]
    passthrough = next((e["reason"] for e in events if e.get("type") == "passthrough"), None)
    return {
        "events": len(events),
        "calls": kinds["call"] + served,
        "hits": kinds["hit"],
        "wait_hits": kinds["wait_hit"],
        "misses": kinds["miss"],
        "hit_rate": served / asked if asked else None,
        "speculations": kinds["speculate"],
        "wasted": kinds["wasted"],
        "cancelled": kinds["cancel"],
        "epochs": kinds["epoch"],
        "saved_ms": round(sum(e.get("saved_ms", 0) for e in events if e.get("type") in SERVED), 3),
        "wasted_ms": round(sum(e.get("ms", 0) for e in events if e.get("type") == "wasted"), 3),
        "width": widths[-1] if widths else None,
        "passthrough": passthrough,
        "tools": {name: dict(c) for name, c in sorted(tools.items())},
    }


def public(event: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in event.items() if k != "arguments"}


def make_handler(trace: Path, port: int, loopback_only: bool) -> type[BaseHTTPRequestHandler]:
    allowed = {f"{h}:{port}" for h in LOOPBACK} | LOOPBACK

    class Handler(BaseHTTPRequestHandler):
        server_version = f"foresight/{__version__}"

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            pass

        def _send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data: object) -> None:
            self._send(status, json.dumps(data).encode(), "application/json")

        def do_GET(self) -> None:  # noqa: N802
            if loopback_only and self.headers.get("Host", "") not in allowed:
                self._json(403, {"error": "forbidden host"})
                return
            url = urlsplit(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            if url.path.startswith("/api/"):
                events = read_events(trace) if trace.exists() else []
                if url.path == "/api/summary":
                    self._json(200, {"source": "live", "trace": trace.name, **summarize(events)})
                elif url.path == "/api/events":
                    try:
                        after = max(0, int(query.get("after", "0")))
                    except ValueError:
                        self._json(400, {"error": "after must be an integer"})
                        return
                    self._json(
                        200, {"next": len(events), "events": [public(e) for e in events[after:]]}
                    )
                else:
                    self._json(404, {"error": "not found"})
                return
            root = STATIC.resolve()
            target = (root / url.path.lstrip("/")).resolve()
            if not target.is_relative_to(root):
                self._json(404, {"error": "not found"})
                return
            if not target.is_file():
                target = root / "index.html"
            if not target.is_file():
                self._json(404, {"error": "the page is not built; run `cd web && npm run build`"})
                return
            kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self._send(200, target.read_bytes(), kind)

    return Handler


def serve(trace: Path, host: str = "127.0.0.1", port: int = 8767) -> None:
    loopback_only = host in {"127.0.0.1", "localhost", "::1"}
    httpd = ThreadingHTTPServer((host, port), make_handler(trace, port, loopback_only))
    print(f"foresight cockpit on http://127.0.0.1:{port}  (Ctrl+C to stop)", file=sys.stderr)
    with contextlib.suppress(KeyboardInterrupt):
        httpd.serve_forever()
