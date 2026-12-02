"""The same three tools on the official `mcp` Python SDK (optional: uv sync --extra mcp).

Run:  uv run --extra mcp python -m tool_labs.mcp_lab.sdk_server
SDK API names changed between major versions; this file targets mcp 2.x (MCPServer). Check the
current SDK documentation before copying it.
"""

from __future__ import annotations

from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .qa_tools import ArgumentError, QaShiftTools, ToolFailure, flaws_from_env

tools = QaShiftTools(flaws_from_env())
server = MCPServer("qa-shift-course", instructions="Read-only access to the QA Shift course.")


def _run(name: str, **args):
    try:
        return tools.call(name, args)
    except (ArgumentError, ToolFailure) as exc:
        raise ToolError(str(exc)) from exc  # shown to the model with isError true; other exceptions are hidden


@server.tool(description="Keyword search over the QA Shift course text. Returns lesson ids, titles, "
                         "scores and snippets. Read-only.")
def search_course(query: Annotated[str, Field(min_length=1, max_length=200)],
                  k: Annotated[int, Field(ge=1, le=10)] = 3) -> dict:
    return _run("search_course", query=query, k=k)


@server.tool(description="Fetch the text of one QA Shift lesson by id, for example 'm3-l3'. Read-only.")
def get_lesson(lesson_id: Annotated[str, Field(pattern=r"^[a-z0-9]+-[a-z0-9]+$")],
               max_chars: Annotated[int, Field(ge=200, le=8000)] = 2000) -> dict:
    return _run("get_lesson", lesson_id=lesson_id, max_chars=max_chars)


@server.tool(description="List the lessons of one QA Shift module by module id, for example 'm17'. Read-only.")
def list_lessons(module_id: Annotated[str, Field(pattern=r"^[a-z0-9]+$")]) -> dict:
    return _run("list_lessons", module_id=module_id)


if __name__ == "__main__":
    server.run("stdio")
