# aheadly

**A transparent MCP proxy that runs the read-only tool call an agent is likely to make next, before it asks.**

aheadly sits between an MCP client (Claude Code, Cursor, any agent) and an MCP server over stdio. After each tool
call it predicts the next one from the recent history of calls, the way a CPU predicts where an indirect branch will
jump, and runs the most likely candidates on the server in the background. If the agent then asks for one of them,
the answer is already there. Only tools on an allowlist you write are ever run early, and any other call (anything
that may write) discards everything in flight before it is forwarded, so a stale read is never served.

```
client ──stdio──▶ aheadly proxy ──stdio──▶ MCP server
                    │  tools/call?  ─▶ speculation table: ready → answer now (0 ms)
                    │                                    running → wait for it
                    │                                    absent → forward
                    │  not on the allowlist? ─▶ advance the write epoch, cancel in-flight speculations, forward
                    │  after each call ─▶ predictor (history-indexed target tables, Rust) ─▶ top K candidates
                    │                     ─▶ allowlisted + not already running ─▶ speculative tools/call
                    └─▶ telemetry (JSON lines) ─▶ cockpit
```

**Status.** The proxy, policy, telemetry, cockpit, CLI, tests and CI are complete. The proxy relays every message
unchanged today; acceleration switches on when the hand-written parts exist. They are being written as a learning
project: the predictor, the canonical key, the speculation table, the width controller, the accelerator's decisions
and the replay harness.

| Part | State |
|---|---|
| Stdio proxy, policy, telemetry, cockpit, CLI, tests, CI | complete |
| History-indexed target predictor (`aheadly_core/src/predictor.rs`) | in progress |
| Canonical call keys (`aheadly/canon.py`) | in progress |
| Speculation table with write epochs (`aheadly/table.py`) | in progress |
| Adaptive width controller (`aheadly/breaker.py`) | in progress |
| Accelerator decisions (`aheadly/accelerator.py`) | in progress |
| Offline replay benchmark (`aheadly/replay.py`) | in progress |
| Streamable HTTP transport, coverage hits, memory across sessions | planned |
| Streaming hints from the model's token stream | planned |

## Safety rules

| Rule | What it means |
|---|---|
| Allowlist only | A tool runs early only if your policy file lists it. A server's `readOnlyHint` is printed as a suggestion and never trusted on its own. The proxy checks the allowlist itself, not only the code that decides what to predict. |
| Write epochs | A call to any tool not on the allowlist advances an epoch before it is forwarded. Results from an older epoch are dropped, never served. |
| Exact answers | A response served from a speculation is the server's response, with only its `id` changed to the client's. |
| Bounded work | At most `max_width` (0 to 3) speculations after each call, falling to 0 when predictions keep missing. |
| Transparent by default | With no policy, or until the accelerator exists, every byte is relayed unchanged. |

## Quick start

```bash
uv venv --python 3.13 .venv && source .venv/bin/activate
uv pip install -e '.[dev]'          # maturin builds the Rust extension
pytest -ra                          # each skip names the piece it waits for
```

After editing Rust: `maturin develop --release`. The scaffold is healthy when these pass:

```bash
cargo clippy --all-targets -- -D warnings && cargo test
ruff check . && pytest -ra
(cd web && npm ci && npm run build) # strict TypeScript, then the cockpit into aheadly/ui/static
```

Put aheadly in front of a server in your MCP client's configuration:

```json
{ "mcpServers": { "files": {
    "command": "aheadly",
    "args": ["proxy", "--policy", "policy.toml", "--trace", "session.jsonl", "--", "npx", "-y", "@modelcontextprotocol/server-filesystem", "."]
} } }
```

Then watch it: `aheadly cockpit session.jsonl` (http://127.0.0.1:8767). `policy.example.toml` is a starting policy.

## Command line

In `proxy` mode standard output carries MCP protocol bytes only, and aheadly exits with the server's own exit code.
Otherwise standard output carries data (JSON) and the exit codes are `0` success, `1` a aheadly error (a bad policy,
an unbuilt piece), `2` usage. Messages always go to standard error.

| Command | Does |
|---|---|
| `aheadly proxy [--policy P] [--trace T] [--record-arguments] -- CMD ...` | run an MCP server behind aheadly |
| `aheadly cockpit TRACE [--port 8767]` | serve the cockpit for a telemetry file |
| `aheadly replay TRACE [--policy P]` | simulate acceleration over a recorded session; JSON report |
| `aheadly anonymize TRACE OUT` | hash every argument string (keyed by `AHEADLY_SALT`) so a session can be shared |
| `aheadly key TOOL [ARGS_JSON]` | print a call's canonical key |

`--record-arguments` adds each call's arguments to the trace so it can be replayed. Arguments can contain file paths
and contents; the cockpit never serves them.

```bash
aheadly replay traces/agent-session.jsonl --policy policy.example.toml | jq '{hits, misses, saved_ms}'
```

## Layout

| Path | Holds |
|---|---|
| `aheadly_core/` | The PyO3 crate, imported as `aheadly._core`: `lib.rs` (the finished boundary), `predictor.rs`. |
| `aheadly/` | `proxy.py` (stdio relay), `policy.py`, `telemetry.py`, `canon.py`, `table.py`, `breaker.py`, `accelerator.py`, `replay.py`, `server.py`, `cli.py`. |
| `aheadly/ui/static/` | The built cockpit. |
| `web/` | The cockpit source: React and TypeScript. `src/sample.json` is an illustrative session. |
| `traces/agent-session.jsonl` | A synthetic recorded session (73 calls of a coding agent) for replay and tests. |
| `tests/` | Contract tests, and `fake_server.py`, a minimal MCP server. A test whose code is not written yet skips itself. |

## Sharing a session

Recorded arguments can contain file paths and contents. `aheadly anonymize` rewrites every string inside them as a
keyed hash (`AHEADLY_SALT`, 16 to 64 bytes, kept private): which calls were identical survives, so replay gives the
same result, and nothing readable does.

## Cockpit

Four figures at one size: time saved (green), time spent on unused guesses (red), calls answered early and writes;
the session as a lap chart, one lane each for answered early, asked the server, speculated and the guesses in parallel
(the width K), with every write a grey rule through all lanes and each tick naming its time and tool on hover; the
tools ranked by calls answered early; and every event in words, newest first, filtered by kind, with a mark whose
colour the legend explains and a pause for live sessions. It polls a running session
every second. With no server it shows a bundled, illustrative session and says so.

## Author & License

* **Frendzo Charles Pelagio** — Core Systems Architecture & Engine Implementation
* **License** — Refer to the repository's `LICENSE` file for terms and conditions.
