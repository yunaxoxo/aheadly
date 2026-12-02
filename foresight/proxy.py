"""The transparent stdio MCP proxy. Finished plumbing.

    client ⇄ (stdin/stdout of foresight) ⇄ proxy ⇄ (stdin/stdout of the child) ⇄ MCP server

MCP's stdio transport is newline-delimited JSON-RPC. The proxy relays every
line unchanged except:

* a client ``tools/call`` request goes through the accelerator, which may
  answer it from a speculation instead of forwarding it;
* a server response to one of the proxy's own speculative requests (ids
  ``"foresight-<n>"``) goes to the accelerator and never reaches the client.

The proxy writes protocol bytes, and only protocol bytes, to standard output;
everything else goes to standard error or the telemetry file. It speculates
only after the client has sent ``notifications/initialized``, and only tools
on the allowlist (checked here as well as in the accelerator).
"""

from __future__ import annotations

import asyncio
import itertools
import json
import sys
from collections.abc import Callable
from typing import Any

from foresight.accelerator import Accelerator
from foresight.breaker import WidthController
from foresight.errors import FenceError, ForesightError, stub_name
from foresight.policy import Policy, suggestions
from foresight.table import SpeculationTable
from foresight.telemetry import Telemetry

LINE_LIMIT = 32 * 1024 * 1024  # largest single JSON-RPC message accepted
SPEC_PREFIX = "foresight-"

AcceleratorFactory = Callable[["Proxy"], Accelerator]


def default_accelerator(proxy: Proxy) -> Accelerator:
    from foresight import _core

    return Accelerator(
        proxy,
        _core.Predictor(),
        SpeculationTable(),
        WidthController(proxy.policy.max_width),
        proxy.policy,
        proxy.telemetry,
    )


def _parse(line: bytes) -> dict[str, Any] | None:
    try:
        msg = json.loads(line)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return msg if isinstance(msg, dict) else None


def log(message: str) -> None:
    print(f"foresight: {message}", file=sys.stderr, flush=True)


class Proxy:
    def __init__(
        self,
        command: list[str],
        policy: Policy,
        telemetry: Telemetry,
        accelerator: AcceleratorFactory | None = default_accelerator,
        *,
        record_arguments: bool = False,
    ) -> None:
        self.record_arguments = record_arguments
        self.command = command
        self.policy = policy
        self.telemetry = telemetry
        self._factory = accelerator
        self.accel: Accelerator | None = None
        self.ready = False
        self._ids = itertools.count()
        self._spec_ids: set[str] = set()
        # client id -> (tool, arguments if recorded, sent at)
        self._calls: dict[object, tuple[str, dict[str, Any] | None, float]] = {}
        self._tool_lists: set[object] = set()
        self._child: asyncio.subprocess.Process | None = None
        self._write_lock = asyncio.Lock()
        self._tasks: set[asyncio.Task[None]] = set()

    # ProxyHandle -------------------------------------------------------------

    def speculate(self, tool: str, arguments: dict[str, Any]) -> str:
        if not self.policy.is_speculable(tool):
            raise FenceError(tool)
        if not self.ready:
            raise ForesightError("cannot speculate before the session is initialized")
        request_id = f"{SPEC_PREFIX}{next(self._ids)}"
        self._spec_ids.add(request_id)
        message = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        self._spawn(self._to_server(json.dumps(message).encode() + b"\n"))
        return request_id

    def cancel(self, request_id: str, reason: str) -> None:
        if request_id not in self._spec_ids:
            return
        self._spec_ids.discard(request_id)
        note = {
            "jsonrpc": "2.0",
            "method": "notifications/cancelled",
            "params": {"requestId": request_id, "reason": reason},
        }
        self._spawn(self._to_server(json.dumps(note).encode() + b"\n"))
        self.telemetry.emit("cancel", id=request_id, reason=reason)

    # Plumbing ----------------------------------------------------------------

    def _spawn(self, coro: Any) -> None:
        task = asyncio.ensure_future(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _to_server(self, line: bytes) -> None:
        assert self._child is not None and self._child.stdin is not None
        async with self._write_lock:
            self._child.stdin.write(line)
            await self._child.stdin.drain()

    @staticmethod
    def _to_client(line: bytes) -> None:
        sys.stdout.buffer.write(line if line.endswith(b"\n") else line + b"\n")
        sys.stdout.buffer.flush()

    def _disable(self, exc: BaseException) -> bool:
        """Turn acceleration off if ``exc`` is an unbuilt stub. Returns False for real errors."""
        stub = stub_name(exc)
        if stub is None:
            return False
        if self.accel is not None:
            log(f"accelerator not built yet ({stub}); passing traffic through unchanged")
            self.telemetry.emit("passthrough", reason=f"not built yet: {stub}")
        self.accel = None
        return True

    def _track(self, msg: dict[str, Any]) -> None:
        """Remember a forwarded call so its response can be timed (and, if asked, recorded)."""
        params = msg.get("params") or {}
        arguments = (params.get("arguments") or {}) if self.record_arguments else None
        self._calls[msg.get("id")] = (
            str(params.get("name", "")),
            arguments,
            self.telemetry.now_ms(),
        )

    async def _handle_call(self, msg: dict[str, Any], line: bytes) -> None:
        answer = None
        if self.accel is not None:
            try:
                answer = await self.accel.on_tool_call(msg)
            except BaseException as exc:
                if not self._disable(exc):
                    raise
        if answer is not None:
            self._to_client(json.dumps(answer).encode())
        else:
            self._track(msg)
            await self._to_server(line)
        if self.accel is not None:
            try:
                await self.accel.after_tool_call(msg)
            except BaseException as exc:
                if not self._disable(exc):
                    raise

    async def _pump_client(self, reader: asyncio.StreamReader) -> None:
        while line := await reader.readline():
            msg = _parse(line)
            method = msg.get("method") if msg else None
            if msg is not None and method == "tools/call" and "id" in msg:
                if self.accel is not None:
                    self._spawn(self._handle_call(msg, line))
                    continue
                # Passing through: forward in place so message order is exactly preserved.
                self._track(msg)
            if method == "tools/list" and msg is not None:
                self._tool_lists.add(msg.get("id"))
            elif method == "notifications/initialized":
                self.ready = True
            await self._to_server(line)
        assert self._child is not None and self._child.stdin is not None
        self._child.stdin.close()

    async def _pump_server(self) -> None:
        assert self._child is not None and self._child.stdout is not None
        while line := await self._child.stdout.readline():
            msg = _parse(line)
            is_response = msg is not None and "method" not in msg and "id" in msg
            request_id = msg.get("id") if is_response and msg is not None else None
            if is_response and isinstance(request_id, str) and request_id in self._spec_ids:
                self._spec_ids.discard(request_id)
                if self.accel is not None and msg is not None:
                    try:
                        self.accel.on_speculative_response(request_id, msg)
                    except BaseException as exc:
                        if not self._disable(exc):
                            raise
                continue
            if is_response and request_id in self._tool_lists and msg is not None:
                self._tool_lists.discard(request_id)
                tools = (msg.get("result") or {}).get("tools") or []
                if hints := suggestions(tools, self.policy):
                    log(
                        "tools marked read-only by the server; add to the allowlist to speculate: "
                        + ", ".join(hints)
                    )
            if is_response and request_id in self._calls:
                tool, arguments, sent = self._calls.pop(request_id)
                extra = {} if arguments is None else {"arguments": arguments}
                ms = round(self.telemetry.now_ms() - sent, 3)
                self.telemetry.emit("call", tool=tool, ms=ms, **extra)
            self._to_client(line)

    async def run(self) -> int:
        if not self.policy.allow:
            log("empty allowlist: passing traffic through unchanged")
        elif self._factory is not None:
            try:
                self.accel = self._factory(self)
            except BaseException as exc:
                stub = stub_name(exc)
                if stub is None:
                    raise
                log(f"accelerator not built yet ({stub}); passing traffic through unchanged")
                self.telemetry.emit("passthrough", reason=f"not built yet: {stub}")
        self._child = await asyncio.create_subprocess_exec(
            *self.command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            limit=LINE_LIMIT,
        )
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader(limit=LINE_LIMIT)
        await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin)
        client = asyncio.ensure_future(self._pump_client(reader))
        server = asyncio.ensure_future(self._pump_server())
        await server  # the server's stdout closes when it exits
        client.cancel()
        code = await self._child.wait()
        self.telemetry.close()
        return code
