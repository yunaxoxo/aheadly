"""The ``foresight`` command. Finished plumbing.

Standard output: in ``proxy`` mode, MCP protocol bytes only; otherwise data
(JSON). Messages go to standard error. Exit codes: ``proxy`` exits with the
server's own code; otherwise 0 success, 1 a foresight error (including an
unbuilt stub or a bad policy), 2 usage.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import sys
from pathlib import Path

from foresight import anonymize, canon, replay, server
from foresight.errors import ForesightError, stub_name
from foresight.policy import Policy
from foresight.proxy import Proxy
from foresight.telemetry import Telemetry


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="foresight", description="Speculative MCP proxy.")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("proxy", help="run an MCP server behind foresight (stdio)")
    sp.add_argument("--policy", type=Path, help="TOML allowlist; none means pass-through")
    sp.add_argument("--trace", type=Path, help="append telemetry events (JSON lines) here")
    sp.add_argument(
        "--record-arguments",
        action="store_true",
        help="include tool arguments in `call` events, for replay (they may contain file contents)",
    )
    sp.add_argument(
        "server", nargs=argparse.REMAINDER, help="-- the server command and its arguments"
    )

    sp = sub.add_parser("cockpit", help="serve the cockpit for a telemetry file")
    sp.add_argument("trace", type=Path)
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8767)

    sp = sub.add_parser("replay", help="simulate acceleration over a recorded session")
    sp.add_argument("trace", type=Path)
    sp.add_argument("--policy", type=Path)

    sp = sub.add_parser(
        "anonymize", help="hash every argument string so a recorded session can be shared"
    )
    sp.add_argument("trace", type=Path)
    sp.add_argument("out", type=Path)
    sp.add_argument(
        "--salt-env", default="FORESIGHT_SALT", help="environment variable holding the salt"
    )

    sp = sub.add_parser("key", help="print the canonical key of a tool call")
    sp.add_argument("tool")
    sp.add_argument("arguments", nargs="?", default="{}", help="JSON object")
    return p


def run(args: argparse.Namespace) -> int:
    match args.command:
        case "proxy":
            command = args.server[1:] if args.server[:1] == ["--"] else args.server
            if not command:
                raise ForesightError("give the server command after --")
            proxy = Proxy(
                command,
                Policy.load(args.policy),
                Telemetry(args.trace),
                record_arguments=args.record_arguments,
            )
            return asyncio.run(proxy.run())
        case "cockpit":
            server.serve(args.trace, args.host, args.port)
        case "replay":
            report = replay.replay(replay.load_calls(args.trace), Policy.load(args.policy))
            json.dump(dataclasses.asdict(report), sys.stdout, indent=2)
            sys.stdout.write("\n")
        case "anonymize":
            salt = os.environ.get(args.salt_env, "").encode()
            if not 16 <= len(salt) <= 64:
                raise ForesightError(f"set {args.salt_env} to a private salt of 16 to 64 bytes")
            if args.out.resolve() == args.trace.resolve():
                raise ForesightError("write to a different file; the original is left untouched")
            count = anonymize.anonymize(args.trace, args.out, salt)
            print(f"foresight: {count} events written to {args.out}", file=sys.stderr)
        case "key":
            try:
                arguments = json.loads(args.arguments)
            except json.JSONDecodeError as exc:
                raise ForesightError(f"arguments are not JSON: {exc}") from exc
            print(canon.canonical_key(args.tool, arguments))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except ForesightError as exc:
        print(f"foresight: {exc}", file=sys.stderr)
        return 1
    except BaseException as exc:
        stub = stub_name(exc)
        if stub is None:
            raise
        print(f"foresight: not built yet: {stub}", file=sys.stderr)
        return 1
