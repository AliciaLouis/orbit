"""SQLite repository for tracking MCP tool calls for the dashboard."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ....shared.types import new_id, now_iso


@dataclass
class McpCallRecord:
    id: str
    tool_name: str
    project_id: str
    input_summary: str
    result_summary: str
    tokens_used: int = 0
    duration_ms: float = 0.0
    created_at: str = ""


class SqliteMcpCallRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def log(
        self,
        tool_name: str,
        project_id: str,
        input_summary: str,
        result_summary: str,
        tokens_used: int = 0,
        duration_ms: float = 0.0,
    ) -> McpCallRecord:
        record = McpCallRecord(
            id=new_id(),
            tool_name=tool_name,
            project_id=project_id,
            input_summary=input_summary[:200],
            result_summary=result_summary[:200],
            tokens_used=tokens_used,
            duration_ms=round(duration_ms, 2),
            created_at=now_iso(),
        )
        self.conn.execute(
            """INSERT INTO mcp_call
               (id, tool_name, project_id, input_summary, result_summary, tokens_used, duration_ms, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                record.id,
                record.tool_name,
                record.project_id,
                record.input_summary,
                record.result_summary,
                record.tokens_used,
                record.duration_ms,
                record.created_at,
            ),
        )
        self.conn.commit()
        return record

    def list_recent(self, project_id: str | None = None, limit: int = 50) -> list[McpCallRecord]:
        if project_id:
            rows = self.conn.execute(
                "SELECT * FROM mcp_call WHERE project_id = ? ORDER BY created_at DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM mcp_call ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            McpCallRecord(
                id=r["id"],
                tool_name=r["tool_name"],
                project_id=r["project_id"],
                input_summary=r["input_summary"],
                result_summary=r["result_summary"],
                tokens_used=r["tokens_used"],
                duration_ms=r["duration_ms"],
                created_at=r["created_at"],
            )
            for r in rows
        ]
