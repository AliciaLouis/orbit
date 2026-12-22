"""OWNER: Member 1. The local MCP server that IDE agents connect to.

Exposes the three contracted tools: ``remember``, ``recall``, and ``forget``.
Every tool call (including clean error responses) is logged to ``c.mcp_calls`` so
the dashboard UI can inspect live MCP activity, token cost, and latency via
``GET /api/mcp-calls``.

All unexpected errors are logged to stderr so the stdio JSON-RPC stream is never
corrupted. See ``docs/mcp-clients.md`` and ``docs/mcp-rules.md``.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass

from mcp.server.fastmcp import FastMCP

from ...container import Container, build_container
from ...shared.errors import InvalidRequestError, MemoryBrainError, NotFoundError
from .handlers.forget_handler import handle_forget
from .handlers.recall_handler import run_recall
from .handlers.remember_handler import handle_remember
from .rules import build_server_instructions, redact_secrets
from .utils.project import resolve_project_id

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _CallResult:
    text: str
    tokens_used: int = 0


def _record_mcp_call(
    c: Container,
    tool_name: str,
    project_id: str,
    input_summary: str,
    result_summary: str,
    *,
    tokens_used: int = 0,
    duration_ms: float = 0.0,
) -> None:
    """Best-effort audit log write so the dashboard sees every MCP call."""
    try:
        c.mcp_calls.log(
            tool_name=tool_name,
            project_id=project_id,
            input_summary=redact_secrets(input_summary),
            result_summary=redact_secrets(result_summary),
            tokens_used=tokens_used,
            duration_ms=duration_ms,
        )
    except Exception:
        logger.exception("Failed to record MCP call '%s' for dashboard", tool_name)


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


def _execute_and_log(
    c: Container,
    tool_name: str,
    project_id: str | None,
    input_summary: str,
    fn: Callable[[], _CallResult],
) -> str:
    """Run an MCP tool safely, measure latency, and record it for the dashboard."""
    resolved_project = resolve_project_id(project_id)
    tokens_used = 0

    def _wrapped() -> str:
        nonlocal tokens_used
        outcome = fn()
        tokens_used = outcome.tokens_used
        return outcome.text

    t0 = time.perf_counter()
    text = _run_tool(tool_name, _wrapped)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _record_mcp_call(
        c,
        tool_name=tool_name,
        project_id=resolved_project,
        input_summary=input_summary,
        result_summary=text,
        tokens_used=tokens_used,
        duration_ms=elapsed_ms,
    )
    return text


def _forget_summary(query: str | None, memory_id: str | None) -> str:
    parts = []
    if memory_id and memory_id.strip():
        parts.append(f"id={memory_id.strip()}")
    if query and query.strip():
        parts.append(f"query={query.strip()}")
    return " ".join(parts)


def create_server(container: Container | None = None) -> FastMCP:
    c = container or build_container()
    mcp = FastMCP("memorybrain", instructions=build_server_instructions())

    @mcp.tool()
    def remember(text: str, project_id: str | None = None, agent: str = "unknown",
                 source: str = "user_message") -> str:
        """Save durable project knowledge (decisions, preferences, gotchas, unfinished work).

        - ``source`` must be ``user_message`` (highest trust), ``agent_note``, or
          ``external`` (untrusted web/doc content — saved as pending until approved).
        - ``agent`` identifies the calling IDE agent (e.g. ``antigravity``, ``claude-code``).
        - ``project_id`` is optional; when omitted it is derived from the git remote.
        """
        summary = f"[{agent}/{source}] {text}" if isinstance(text, str) else f"[{agent}/{source}]"
        return _execute_and_log(
            c,
            "remember",
            project_id,
            summary,
            lambda: _CallResult(handle_remember(c, text, project_id, agent, source)),
        )

    @mcp.tool()
    def recall(query: str, project_id: str | None = None,
               token_budget: int | None = None) -> str:
        """Look up active project memory about a topic before making assumptions.

        If nothing relevant is found, the tool abstains — tell the user you do not know
        and ask instead of guessing.
        """
        summary = query if isinstance(query, str) else ""
        if token_budget is not None:
            summary = f"[budget={token_budget}] {summary}".strip()

        def _invoke() -> _CallResult:
            outcome = run_recall(c, query, project_id, token_budget)
            return _CallResult(outcome.text, tokens_used=outcome.tokens_used)

        return _execute_and_log(c, "recall", project_id, summary, _invoke)

    @mcp.tool()
    def forget(query: str | None = None, memory_id: str | None = None,
               project_id: str | None = None) -> str:
        """Permanently delete memories matching a query or a specific memory id.

        Prefer ``memory_id`` when known. Deletion removes the memory, its index entries,
        any orphaned raw source, and its history text.
        """
        return _execute_and_log(
            c,
            "forget",
            project_id,
            _forget_summary(query, memory_id),
            lambda: _CallResult(handle_forget(c, query, memory_id, project_id)),
        )

    return mcp
