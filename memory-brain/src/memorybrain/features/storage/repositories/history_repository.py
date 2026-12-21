"""OWNER: Member 2. Audit trail of everything that happened to a memory."""
from __future__ import annotations

import sqlite3

from ....shared.types import MemoryEvent


def _row(r: sqlite3.Row) -> MemoryEvent:
    return MemoryEvent(id=r["id"], memory_id=r["memory_id"], project_id=r["project_id"],
                       event=r["event"], actor=r["actor"], old_text=r["old_text"],
                       new_text=r["new_text"], at=r["at"])


class SqliteHistoryRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def add(self, event: MemoryEvent) -> None:
        self.conn.execute(
            "INSERT INTO memory_event (id, memory_id, project_id, event, actor, old_text, "
            "new_text, at) VALUES (?,?,?,?,?,?,?,?)",
            (event.id, event.memory_id, event.project_id, event.event, event.actor,
             event.old_text, event.new_text, event.at),
        )
        self.conn.commit()

    def list_for_memory(self, memory_id: str) -> list[MemoryEvent]:
        rows = self.conn.execute(
            "SELECT * FROM memory_event WHERE memory_id = ? ORDER BY at", (memory_id,))
        return [_row(r) for r in rows]

    def list_for_project(self, project_id: str, limit: int = 100) -> list[MemoryEvent]:
        rows = self.conn.execute(
            "SELECT * FROM memory_event WHERE project_id = ? ORDER BY at DESC LIMIT ?",
            (project_id, limit))
        return [_row(r) for r in rows]

    def redact_memory(self, memory_id: str) -> None:
        """Wipe stored text for a memory (used by forget). The event rows stay as an audit trail."""
        self.conn.execute(
            "UPDATE memory_event SET old_text = NULL, new_text = NULL WHERE memory_id = ?",
            (memory_id,))
        self.conn.commit()
