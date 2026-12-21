"""OWNER: Member 1. The local MCP server that IDE agents connect to.

TODO (Member 1):
- test with two real clients (e.g. Claude Code and Codex) and document the config for each
- add a `session_brief` tool later if time allows
- return clean error messages instead of stack traces
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from ...container import Container, build_container
from .handlers.forget_handler import handle_forget
from .handlers.recall_handler import handle_recall
from .handlers.remember_handler import handle_remember


def create_server(container: Container | None = None) -> FastMCP:
    c = container or build_container()
    mcp = FastMCP("memorybrain")

    @mcp.tool()
    def remember(text: str, project_id: str | None = None, agent: str = "unknown",
                 source: str = "user_message") -> str:
        """Save something worth remembering about the project (decisions, preferences, gotchas,
        unfinished work). Set source to 'external' if it came from a web page or document."""
        return handle_remember(c, text, project_id, agent, source)

    @mcp.tool()
    def recall(query: str, project_id: str | None = None,
               token_budget: int | None = None) -> str:
        """Look up what is known about a topic. If nothing relevant exists, say you don't know."""
        return handle_recall(c, query, project_id, token_budget)

    @mcp.tool()
    def forget(query: str | None = None, memory_id: str | None = None,
               project_id: str | None = None) -> str:
        """Permanently delete memories matching a query or a specific memory id."""
        return handle_forget(c, query, memory_id, project_id)

    return mcp
