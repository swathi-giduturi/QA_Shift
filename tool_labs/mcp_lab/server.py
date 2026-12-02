"""A minimal MCP server over stdio, written without the SDK so every message is visible.

Run:  uv run python -m tool_labs.mcp_lab.server
Speaks newline-delimited JSON-RPC 2.0 on stdin and stdout (MCP stdio transport). Logs go to stderr.
Implements initialize, notifications/initialized, ping, tools/list and tools/call.
"""

from __future__ import annotations

import json
import sys
from typing import Any

from .qa_tools import ArgumentError, QaShiftTools, ToolFailure, flaws_from_env

PROTOCOL_VERSION = "2025-06-18"
SUPPORTED = {"2025-06-18", "2025-03-26", "2024-11-05"}


def error(id_: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def handle(tools: QaShiftTools, msg: Any) -> dict[str, Any] | None:
    """Return the response for one message, or None for a notification."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    method, id_, params = msg["method"], msg.get("id"), msg.get("params") or {}
    if "id" not in msg:  # notification: never answered
        return None
    if method == "initialize":
        asked = params.get("protocolVersion")
        version = asked if asked in SUPPORTED else PROTOCOL_VERSION
        return {"jsonrpc": "2.0", "id": id_, "result": {
            "protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "qa-shift-course", "version": "0.1.0"},
            "instructions": "Read-only access to the QA Shift course: search, list and fetch lessons."}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": id_, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": id_, "result": {"tools": tools.definitions()}}
    if method == "tools/call":
        if not isinstance(params.get("name"), str):
            return error(id_, -32602, "params.name must be a string")
        try:
            result = tools.call(params["name"], params.get("arguments"))
        except ArgumentError as exc:
            return error(id_, -32602, str(exc))
        except ToolFailure as exc:
            return {"jsonrpc": "2.0", "id": id_, "result": {
                "content": [{"type": "text", "text": str(exc)}], "isError": True}}
        return {"jsonrpc": "2.0", "id": id_, "result": {
            "content": [{"type": "text", "text": json.dumps(result)}],
            "structuredContent": result, "isError": False}}
    return error(id_, -32601, f"Method not found: {method}")


def main() -> None:
    tools = QaShiftTools(flaws_from_env())
    print(f"qa-shift-course server ready, flaws={sorted(tools.flaws)}", file=sys.stderr, flush=True)
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply: dict[str, Any] | None = error(None, -32700, "Parse error")
        else:
            reply = handle(tools, msg)
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
