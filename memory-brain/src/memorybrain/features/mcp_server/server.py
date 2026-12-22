"""OWNER: Member 1. The local MCP server that IDE agents connect to.

Exposes the three contracted tools: ``remember``, ``recall``, and ``forget``.
All tool errors are converted to clean, user-friendly messages; unexpected details
are logged to stderr so the stdio JSON-RPC stream is never corrupted.

See ``docs/mcp-clients.md`` for client configuration examples (Claude Code, Codex,
Cursor, and VS Code).
"""
from __future__ import annotations

<<<<<<< HEAD
import logging
import sqlite3
from collections.abc import Callable
=======
import time
>>>>>>> 3030a3faa94e8d6e89b571f32014b1cc05061e54

from mcp.server.fastmcp import FastMCP

from ...container import Container, build_container
from ...shared.errors import InvalidRequestError, MemoryBrainError, NotFoundError
from .handlers.forget_handler import handle_forget
from .handlers.recall_handler import handle_recall
from .handlers.remember_handler import handle_remember
from .utils.project import resolve_project_id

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
<<<<<<< HEAD
        """Save durable project knowledge (decisions, preferences, gotchas, unfinished work).

        - ``source`` must be ``user_message`` (highest trust), ``agent_note``, or
          ``external`` (untrusted web/doc content — saved as pending until approved).
        - ``agent`` identifies the calling IDE agent (e.g. ``claude-code``, ``codex``).
        - ``project_id`` is optional; when omitted it is derived from the git remote.
        """
        return _run_tool("remember", lambda: handle_remember(c, text, project_id, agent, source))
=======
        """Save something worth remembering about the project (decisions, preferences, gotchas,
        unfinished work). Set source to 'external' if it came from a web page or document."""
        t0 = time.perf_counter()
        res = handle_remember(c, text, project_id, agent, source)
        c.mcp_calls.log("remember", resolve_project_id(project_id), text, res,
                        duration_ms=(time.perf_counter() - t0) * 1000)
        return res
>>>>>>> 3030a3faa94e8d6e89b571f32014b1cc05061e54

    @mcp.tool()
    def recall(query: str, project_id: str | None = None,
               token_budget: int | None = None) -> str:
<<<<<<< HEAD
        """Look up active project memory about a topic before making assumptions.

        If nothing relevant is found, the tool abstains — tell the user you do not know
        and ask instead of guessing.
        """
        return _run_tool("recall", lambda: handle_recall(c, query, project_id, token_budget))
=======
        """Look up what is known about a topic. If nothing relevant exists, say you don't know."""
        t0 = time.perf_counter()
        res = handle_recall(c, query, project_id, token_budget)
        c.mcp_calls.log("recall", resolve_project_id(project_id), query, res,
                        duration_ms=(time.perf_counter() - t0) * 1000)
        return res
>>>>>>> 3030a3faa94e8d6e89b571f32014b1cc05061e54

    @mcp.tool()
    def forget(query: str | None = None, memory_id: str | None = None,
               project_id: str | None = None) -> str:
<<<<<<< HEAD
        """Permanently delete memories matching a query or a specific memory id.

        Prefer ``memory_id`` when known. Deletion removes the memory, its index entries,
        any orphaned raw source, and its history text.
        """
        return _run_tool("forget", lambda: handle_forget(c, query, memory_id, project_id))
=======
        """Permanently delete memories matching a query or a specific memory id."""
        t0 = time.perf_counter()
        res = handle_forget(c, query, memory_id, project_id)
        c.mcp_calls.log("forget", resolve_project_id(project_id), query or memory_id or "", res,
                        duration_ms=(time.perf_counter() - t0) * 1000)
        return res
>>>>>>> 3030a3faa94e8d6e89b571f32014b1cc05061e54

    return mcp
