"""OWNER: Member 2. Stores where each memory came from (raw text + trust level)."""
from __future__ import annotations

import sqlite3

from ....lib.db import ensure_project
from ....shared.types import Source, SourceKind


class SqliteSourceRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def add(self, source: Source) -> Source:
        ensure_project(self.conn, source.project_id)
        self.conn.execute(
            "INSERT INTO source (id, project_id, kind, agent, raw_text, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (source.id, source.project_id, source.kind.value, source.agent,
             source.raw_text, source.created_at),
        )
        self.conn.commit()
        return source

    def get(self, source_id: str) -> Source | None:
        r = self.conn.execute("SELECT * FROM source WHERE id = ?", (source_id,)).fetchone()
        if not r:
            return None
        return Source(id=r["id"], project_id=r["project_id"], kind=SourceKind(r["kind"]),
                      agent=r["agent"], raw_text=r["raw_text"], created_at=r["created_at"])

    def delete_if_orphan(self, source_id: str, *, commit: bool = True) -> bool:
        """Raw text may contain the forgotten fact, so remove it once no memory uses it."""
        cur = self.conn.execute(
            "DELETE FROM source WHERE id = ? "
            "AND NOT EXISTS (SELECT 1 FROM memory WHERE source_id = ?)",
            (source_id, source_id),
        )
        if commit:
            self.conn.commit()
        return cur.rowcount > 0

    def redact_text(self, source_id: str, forgotten_text: str, *, commit: bool = True) -> bool:
        """Replace every exact occurrence of forgotten_text in a shared source's raw_text."""
        needle = forgotten_text.strip()
        if not needle:
            return False
        row = self.conn.execute(
            "SELECT raw_text FROM source WHERE id = ?", (source_id,)
        ).fetchone()
        if not row or needle not in row["raw_text"]:
            return False
        redacted = row["raw_text"].replace(needle, "[REDACTED]")
        self.conn.execute(
            "UPDATE source SET raw_text = ? WHERE id = ?", (redacted, source_id)
        )
        if commit:
            self.conn.commit()
        return True
