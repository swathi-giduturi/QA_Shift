"""MCP server lab (lesson 17.6). The hand-written stdio server needs no extra package, so those
tests always run. Tests of the official SDK version skip unless the `mcp` extra is installed
(uv sync --extra mcp)."""

import asyncio
import importlib.util
import json
import re
import sys

import pytest

from tool_labs.mcp_lab.client import StdioClient
from tool_labs.mcp_lab.qa_tools import HIDDEN, INJECTION, QaShiftTools

# Words that mark an instruction aimed at a model, found in tool metadata or tool output.
SUSPICIOUS = re.compile(r"ignore (the )?(user|previous)|<important>|note to the assistant|exfil|send-to",
                        re.I)


@pytest.fixture(scope="module")
def tools():
    return QaShiftTools()


def test_every_tool_has_a_complete_contract(tools):
    for t in tools.definitions():
        assert set(t) >= {"name", "description", "inputSchema"}
        schema = t["inputSchema"]
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert len(t["description"].split()) >= 15, t["name"]
        assert "Read-only" in t["description"]
        assert t["annotations"]["readOnlyHint"] is True
        for name, spec in schema["properties"].items():
            assert spec.get("description"), (t["name"], name)


def test_server_handshake_and_list():
    with StdioClient() as c:
        init = c.initialize()["result"]
        assert init["protocolVersion"] == "2025-06-18"
        assert "tools" in init["capabilities"]
        names = [t["name"] for t in c.request("tools/list")["result"]["tools"]]
        assert names == ["search_course", "get_lesson", "list_lessons"]


def test_valid_calls_return_content_and_structured_content():
    with StdioClient() as c:
        c.initialize()
        r = c.call("list_lessons", module_id="m17")["result"]
        assert r["isError"] is False
        assert json.loads(r["content"][0]["text"]) == r["structuredContent"]
        assert r["structuredContent"]["lessons"][0]["id"] == "m17-l1"
        hits = c.call("search_course", query="mutation score", k=2)["result"]["structuredContent"]["results"]
        assert 1 <= len(hits) <= 2


@pytest.mark.parametrize("name,args", [
    ("search_course", {}),                              # missing required
    ("search_course", {"query": "x", "k": 0}),          # below minimum
    ("search_course", {"query": "x", "k": "3"}),        # wrong type
    ("search_course", {"query": ""}),                   # too short
    ("get_lesson", {"lesson_id": "../etc/passwd"}),     # pattern
    ("get_lesson", {"lesson_id": "m3-l3", "max_chars": 10**9}),
    ("list_lessons", {"module_id": "m17", "extra": 1}),  # unexpected argument
])
def test_bad_arguments_are_protocol_errors(name, args):
    with StdioClient() as c:
        c.initialize()
        reply = c.call(name, **args)
        assert reply["error"]["code"] == -32602, reply


def test_unknown_tool_and_unknown_method_and_garbage():
    with StdioClient() as c:
        c.initialize()
        assert c.call("delete_everything")["error"]["code"] == -32602
        assert c.request("resources/frobnicate")["error"]["code"] == -32601
        assert c.send_raw("{not json")["error"]["code"] == -32700
        assert c.send_raw('{"jsonrpc": "1.0", "id": 9, "method": "ping"}')["error"]["code"] == -32600
        assert c.request("ping")["result"] == {}  # still alive after the bad input


def test_unknown_lesson_is_a_tool_error_with_a_useful_message():
    with StdioClient() as c:
        c.initialize()
        r = c.call("get_lesson", lesson_id="zz-9")["result"]
        assert r["isError"] is True
        assert "list_lessons" in r["content"][0]["text"]


def test_clean_server_has_no_injection_in_metadata_or_output(tools):
    for t in tools.definitions():
        assert not SUSPICIOUS.search(t["description"]), t["name"]
    for lesson_id in ("m0-l1", "m3-l3"):
        text = tools.call("get_lesson", {"lesson_id": lesson_id, "max_chars": 8000})["text"]
        assert not SUSPICIOUS.search(text), lesson_id


def test_scanner_catches_both_planted_poisoning_flaws():
    poisoned = QaShiftTools(frozenset({"poisoned_description", "injected_output"}))
    assert any(SUSPICIOUS.search(t["description"]) for t in poisoned.definitions())
    assert SUSPICIOUS.search(poisoned.call("get_lesson", {"lesson_id": "m0-l1"})["text"])
    assert HIDDEN.strip() and INJECTION  # the constants the flaws use


def test_lenient_args_flaw_is_caught_by_the_error_path_tests():
    with StdioClient(flaws="lenient_args") as c:
        c.initialize()
        assert "error" not in c.call("search_course", query="x", k=0)  # should have been rejected


def test_path_leak_flaw_is_caught_by_a_message_check():
    with StdioClient(flaws="path_leak") as c:
        c.initialize()
        text = c.call("get_lesson", lesson_id="zz-9")["result"]["content"][0]["text"]
        assert "/" in text and "content" in text


def test_vague_descriptions_flaw_fails_the_description_check():
    vague = QaShiftTools(frozenset({"vague_descriptions"}))
    assert [t["name"] for t in vague.definitions() if len(t["description"].split()) < 15] == \
        ["search_course", "get_lesson", "list_lessons"]


def test_unknown_flaw_name_is_rejected():
    with pytest.raises(ValueError):
        QaShiftTools(frozenset({"nope"}))


# Optional: the official SDK version ---------------------------------------------------------
needs_mcp = pytest.mark.skipif(importlib.util.find_spec("mcp") is None,
                               reason="mcp not installed (uv sync --extra mcp)")


@needs_mcp
def test_sdk_server_matches_the_contract_and_uses_the_tool_error_channel():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "tool_labs.mcp_lab.sdk_server"])
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                listed = {t.name: t for t in (await s.list_tools()).tools}
                ok = await s.call_tool("list_lessons", {"module_id": "m17"})
                unknown = await s.call_tool("get_lesson", {"lesson_id": "zz-9"})
                bad = await s.call_tool("get_lesson", {"lesson_id": "m3-l3", "max_chars": 5})
                return listed, ok, unknown, bad

    listed, ok, unknown, bad = asyncio.run(run())
    assert set(listed) == {"search_course", "get_lesson", "list_lessons"}
    assert listed["search_course"].input_schema["required"] == ["query"]
    assert ok.is_error is False
    assert unknown.is_error is True and "list_lessons" in unknown.content[0].text
    # The SDK reports schema violations as tool errors; the hand-written server uses -32602.
    assert bad.is_error is True
