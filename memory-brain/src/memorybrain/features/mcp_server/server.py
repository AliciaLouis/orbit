"""OWNER: Member 1. The local MCP server that IDE agents connect to.

Exposes the three contracted tools: ``remember``, ``recall``, and ``forget``.
All tool errors are converted to clean, user-friendly messages; unexpected details
are logged to stderr so the stdio JSON-RPC stream is never corrupted.

See ``docs/mcp-clients.md`` for client configuration examples (Claude Code, Codex,
Cursor, and VS Code).
"""
from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable

from mcp.server.fastmcp import FastMCP

from ...container import Container, build_container
from ...shared.errors import InvalidRequestError, MemoryBrainError, NotFoundError
from .handlers.forget_handler import handle_forget
from .handlers.recall_handler import handle_recall
from .handlers.remember_handler import handle_remember

logger = logging.getLogger(__name__)


def _run_tool(tool_name: str, fn: Callable[[], str]) -> str:
    """Execute a tool handler and return clean messages instead of stack traces."""
    try:
        return fn()
    except InvalidRequestError as exc:
        return f"Invalid request: {exc}"
    except NotFoundError as exc:
        return f"Not found: {exc}"
    except MemoryBrainError as exc:
        return f"Error: {exc}"
    except sqlite3.Error:
        logger.exception("Database error while executing MCP tool '%s'", tool_name)
        return (
            f"Error: Database problem while running '{tool_name}'. "
            "Check server logs for details."
        )
    except Exception:
        logger.exception("Unexpected error while executing MCP tool '%s'", tool_name)
        return (
            f"Error: Unexpected problem while running '{tool_name}'. "
            "Check server logs for details."
        )


def create_server(container: Container | None = None) -> FastMCP:
    c = container or build_container()
    mcp = FastMCP("memorybrain")

    @mcp.tool()
    def remember(text: str, project_id: str | None = None, agent: str = "unknown",
                 source: str = "user_message") -> str:
        """Save durable project knowledge (decisions, preferences, gotchas, unfinished work).

        - ``source`` must be ``user_message`` (highest trust), ``agent_note``, or
          ``external`` (untrusted web/doc content — saved as pending until approved).
        - ``agent`` identifies the calling IDE agent (e.g. ``claude-code``, ``codex``).
        - ``project_id`` is optional; when omitted it is derived from the git remote.
        """
        return _run_tool("remember", lambda: handle_remember(c, text, project_id, agent, source))

    @mcp.tool()
    def recall(query: str, project_id: str | None = None,
               token_budget: int | None = None) -> str:
        """Look up active project memory about a topic before making assumptions.

        If nothing relevant is found, the tool abstains — tell the user you do not know
        and ask instead of guessing.
        """
        return _run_tool("recall", lambda: handle_recall(c, query, project_id, token_budget))

    @mcp.tool()
    def forget(query: str | None = None, memory_id: str | None = None,
               project_id: str | None = None) -> str:
        """Permanently delete memories matching a query or a specific memory id.

        Prefer ``memory_id`` when known. Deletion removes the memory, its index entries,
        any orphaned raw source, and its history text.
        """
        return _run_tool("forget", lambda: handle_forget(c, query, memory_id, project_id))

    return mcp
