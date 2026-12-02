"""A minimal MCP server over stdio for tests: three read tools and one write tool."""

import json
import sys

TOOLS = [
    {"name": "read_file", "annotations": {"readOnlyHint": True}},
    {"name": "search_code", "annotations": {"readOnlyHint": True}},
    {"name": "list_directory", "annotations": {"readOnlyHint": True}},
    {"name": "edit_file", "annotations": {"destructiveHint": True}},
]
calls = 0

for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue  # notifications
    method, rid = msg.get("method"), msg["id"]
    if method == "initialize":
        result = {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake", "version": "0"},
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        calls += 1
        p = msg["params"]
        text = json.dumps({"tool": p["name"], "arguments": p.get("arguments", {})}, sort_keys=True)
        result = {"content": [{"type": "text", "text": text}], "isError": False}
    else:
        print(
            json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "no"}}),
            flush=True,
        )
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}), flush=True)
