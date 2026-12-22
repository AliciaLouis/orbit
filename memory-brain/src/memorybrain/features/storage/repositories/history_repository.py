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

    def add(self, event: MemoryEvent, *, commit: bool = True) -> None:
        self.conn.execute(
            "INSERT INTO memory_event (id, memory_id, project_id, event, actor, old_text, "
            "new_text, at) VALUES (?,?,?,?,?,?,?,?)",
            (event.id, event.memory_id, event.project_id, event.event, event.actor,
             event.old_text, event.new_text, event.at),
        )
        if commit:
            self.conn.commit()

    def list_for_memory(self, memory_id: str) -> list[MemoryEvent]:
        rows = self.conn.execute(
            "SELECT * FROM memory_event WHERE memory_id = ? ORDER BY at, rowid", (memory_id,))
        return [_row(r) for r in rows]

    def list_for_project(self, project_id: str, limit: int = 100) -> list[MemoryEvent]:
        rows = self.conn.execute(
            "SELECT * FROM memory_event WHERE project_id = ? ORDER BY at DESC, rowid DESC LIMIT ?",
            (project_id, limit))
        return [_row(r) for r in rows]

    def redact_memory(self, memory_id: str, *, commit: bool = True) -> int:
        """Wipe stored text for a memory (used by forget). The event rows stay as an audit trail."""
        cur = self.conn.execute(
            "UPDATE memory_event SET old_text = NULL, new_text = NULL WHERE memory_id = ?",
            (memory_id,))
        if commit:
            self.conn.commit()
        return cur.rowcount

    def redact_text_references(self, project_id: str, text: str, *, commit: bool = True) -> int:
        """Wipe matching text stored on other memories' events (e.g. outdated.new_text)."""
        cur_old = self.conn.execute(
            "UPDATE memory_event SET old_text = NULL WHERE project_id = ? AND old_text = ?",
            (project_id, text))
        cur_new = self.conn.execute(
            "UPDATE memory_event SET new_text = NULL WHERE project_id = ? AND new_text = ?",
            (project_id, text))
        if commit:
            self.conn.commit()
        return cur_old.rowcount + cur_new.rowcount

    def has_text_for_memory(self, memory_id: str) -> bool:
        """Return True if any event row for memory_id still retains old_text or new_text."""
        count = self.conn.execute(
            "SELECT COUNT(*) FROM memory_event "
            "WHERE memory_id = ? AND (old_text IS NOT NULL OR new_text IS NOT NULL)",
            (memory_id,),
        ).fetchone()[0]
        return count > 0

    def has_text_references(self, project_id: str, text: str) -> bool:
        """Return True if any event in project_id still stores exact text in old_text/new_text."""
        count = self.conn.execute(
            "SELECT COUNT(*) FROM memory_event "
            "WHERE project_id = ? AND (old_text = ? OR new_text = ?)",
            (project_id, text, text),
        ).fetchone()[0]
        return count > 0
