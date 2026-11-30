# foresight

**Two-Level Branch Predictor, Intra-Turn Streaming Interceptor & Transparent MCP Proxy**

*Predict mid-stream. Speculate safely. Cancel cleanly. Eliminate tail latency.*

`foresight` brings hardware-style **Yeh & Patt two-level adaptive branch prediction and speculative execution** to modern AI agent runtimes and interactive developer tools. Instead of waiting until an LLM finishes generating a full JSON tool call or a user finishes typing a command, `foresight` intercepts **partial token streams and live keystrokes**—pre-computing high-probability `PURE_READ` operations in isolated, cancellable worker lanes before the request is even committed.

---

## Why `foresight`?

Existing tool prefetchers wait until Step A finishes before guessing Step B, require intrusive code decorators, and lack resource controls when workloads turn unpredictable. `foresight` solves all three at the runtime and protocol layers:

1. **Intra-Turn Streaming & Keystroke Interception:** Parses partial streaming tool-call JSON prefixes and live keystroke streams in real time—launching speculative execution *while* tokens are still arriving and firing cooperative cancellation tokens the millisecond a new token diverges.
2. **Zero-Code-Change Transparent MCP Proxy (`foresight proxy`):** Sits transparently between any MCP client (Claude Code, Cursor, local agents) and downstream MCP servers (such as `sift mcp`), inspecting `Mcp-Method` / `Mcp-Name` metadata and accelerating read-only tool calls without modifying server code.
3. **Rust Two-Level Adaptive Predictor (`foresight_core/`):** Combines a Global History Register (GHR), Pattern History Table (PHT), and streaming prefix trie in Rust via PyO3 to score candidate next actions in `< 50 microseconds`.
4. **Capability Fence & Waste Circuit Breaker:** Enforces a strict `PURE_READ` vs. `MUTATING` capability gate so side-effecting calls never run speculatively, paired with a sliding-window **Waste Circuit Breaker** that dynamically throttles speculation width `K` (`0..3`) when hit rates drop.

---

## Architecture Overview

```text
  [ Streaming Input: Partial LLM Tool-Call Tokens / Live Keystrokes ]
                                  │
                                  ▼
         ┌─────────────────────────────────────────────────┐
         │       foresight_core (Rust / PyO3 Kernel)       │
         │  - 2-Level Adaptive Predictor (GHR + PHT)       │
         │  - Streaming JSON / Keystroke Prefix Trie       │
         │  - Adaptive Width Controller (K = 0..3)         │
         └────────────────────────┬────────────────────────┘
                                  │ Top-K (PURE_READ only)
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
      [ Speculative Lane 0 ]            [ Speculative Lane 1 ]
      (Bounded Worker +                 (Bounded Worker +
       CancellationToken)                CancellationToken)
                 │                                 │
                 └────────────────┬────────────────┘
                                  ▼
                 [ Speculation Verification Table ]
                   ├── EXACT HIT -> 0ms Instant Return & Commit
                   └── DIVERGED  -> Instant Abort & Reclaim Slots
```

---

## Local Development Setup

### Prerequisites
* **Python 3.11+** & **Rust 1.78+** (via `rustup`, for `foresight_core`)
* **Node.js / Playwright** (optional, for `web/` telemetry cockpit E2E audits)

### 1. Clone & Configure
```bash
git clone [https://github.com/yourusername/foresight.git](https://github.com/yourusername/foresight.git)
cd foresight
cp .env.example .env
```

### 2. Build Core Predictor & Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate  # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install maturin pytest hypothesis fastapi uvicorn httpx
maturin develop --release -m foresight_core/Cargo.toml
```

### 3. Run Trace Benchmarks, MCP Proxy & Telemetry Cockpit
```bash
# Run deterministic hit/miss, streaming divergence & cancellation safety tests
pytest

# Wrap any existing MCP server transparently with speculative acceleration
foresight proxy --target "sift mcp"

# Launch the Live Speculation Telemetry Cockpit
uvicorn foresight.server:app --reload
```

---

## Ecosystem Role (`kuro` · `sift` · `drift` · `foresight`)

* **`kuro`** — Deterministic Compute, Static Bounds & O(1) Reverse Execution
* **`sift`** — Zero-Copy `mmap` Hybrid Search & Token-Budgeted Context Packing
* **`drift`** — Local-First Causal State Sync & Quarantined AI Collaboration
* **`foresight`** — Two-Level Branch Prediction & Speculative Execution Runtime

---

## Author & License

* **Frendzo Charles Pelagio** — Core Systems Architecture & Engine Implementation
* **License** — Refer to the repository's `LICENSE` file for terms and conditions.
