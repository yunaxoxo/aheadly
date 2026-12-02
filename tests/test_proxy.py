"""The stdio proxy (finished plumbing): it must be byte-transparent while passing through."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

FAKE = [sys.executable, str(Path(__file__).with_name("fake_server.py"))]

SESSION = [
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2025-06-18"},
    },
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "read_file", "arguments": {"path": "a.rs"}},
    },
    {
        "jsonrpc": "2.0",
        "id": "x",
        "method": "tools/call",
        "params": {"name": "edit_file", "arguments": {"path": "a.rs"}},
    },
    {"jsonrpc": "2.0", "id": 4, "method": "nope"},
]


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    stdin = "".join(json.dumps(m) + "\n" for m in SESSION)
    return subprocess.run(command, input=stdin, capture_output=True, text=True, timeout=30)


def test_pass_through_is_transparent(tmp_path: Path) -> None:
    direct = run(FAKE)
    policy = tmp_path / "policy.toml"
    policy.write_text('[speculate]\nallow = ["read_file"]\n')
    trace = tmp_path / "t.jsonl"
    proxied = run(
        [
            sys.executable,
            "-m",
            "foresight",
            "proxy",
            "--policy",
            str(policy),
            "--trace",
            str(trace),
            "--",
            *FAKE,
        ]
    )
    assert proxied.returncode == 0, proxied.stderr
    # Responses may interleave differently; as a set of lines they are identical.
    assert sorted(proxied.stdout.splitlines()) == sorted(direct.stdout.splitlines())
    events = [json.loads(line) for line in trace.read_text().splitlines()]
    assert [e["tool"] for e in events if e["type"] == "call"] == ["read_file", "edit_file"]
    assert "arguments" not in events[-1]


def test_stdout_is_protocol_only_and_hints_go_to_stderr(tmp_path: Path) -> None:
    proxied = run([sys.executable, "-m", "foresight", "proxy", "--", *FAKE])
    for line in proxied.stdout.splitlines():
        assert json.loads(line)["jsonrpc"] == "2.0"
    assert "empty allowlist" in proxied.stderr


def test_readonly_hints_are_suggestions_only(tmp_path: Path) -> None:
    policy = tmp_path / "policy.toml"
    policy.write_text('[speculate]\nallow = ["read_file"]\n')
    proxied = run(
        [sys.executable, "-m", "foresight", "proxy", "--policy", str(policy), "--", *FAKE]
    )
    assert "list_directory, search_code" in proxied.stderr


def test_record_arguments(tmp_path: Path) -> None:
    trace = tmp_path / "t.jsonl"
    run(
        [
            sys.executable,
            "-m",
            "foresight",
            "proxy",
            "--trace",
            str(trace),
            "--record-arguments",
            "--",
            *FAKE,
        ]
    )
    calls = [json.loads(x) for x in trace.read_text().splitlines()]
    assert calls[0]["arguments"] == {"path": "a.rs"}


def test_missing_server_command_is_exit_1() -> None:
    out = subprocess.run(
        [sys.executable, "-m", "foresight", "proxy"], capture_output=True, text=True
    )
    assert out.returncode == 1 and "server command" in out.stderr
