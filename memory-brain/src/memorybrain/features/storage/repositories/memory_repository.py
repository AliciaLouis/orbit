"""OWNER: Member 2. SQLite implementation of MemoryRepository.

TODO (Member 2):
- add confidence/status filters to list()
- add pagination
- consider FTS5 instead of the memory_keyword table (then delete() must clean it too)
"""
from __future__ import annotations

import sqlite3

from ....lib.db import ensure_project
from ....shared.text import keyword_set
from ....shared.types import Category, Memory, MemoryStatus, now_iso


def _row_to_memory(row: sqlite3.Row) -> Memory:
    return Memory(
        id=row["id"], project_id=row["project_id"], text=row["text"],
        category=Category(row["category"]), status=MemoryStatus(row["status"]),
        confidence=row["confidence"], importance=row["importance"],
        source_id=row["source_id"], supersedes_id=row["supersedes_id"],
        created_at=row["created_at"], updated_at=row["updated_at"],
    )


class SqliteMemoryRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def _index(self, memory: Memory) -> None:
        self.conn.execute("DELETE FROM memory_keyword WHERE memory_id = ?", (memory.id,))
        self.conn.executemany(
            "INSERT INTO memory_keyword (memory_id, keyword) VALUES (?, ?)",
            [(memory.id, kw) for kw in keyword_set(memory.text)],
        )
        self.conn.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory.id,))
        self.conn.execute(
            "INSERT INTO memory_fts (memory_id, text) VALUES (?, ?)",
            (memory.id, memory.text),
        )

    def add(self, memory: Memory) -> Memory:
        ensure_project(self.conn, memory.project_id)
        self.conn.execute(
            """INSERT INTO memory (id, project_id, text, category, status, confidence,
               importance, source_id, supersedes_id, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (memory.id, memory.project_id, memory.text, memory.category.value,
             memory.status.value, memory.confidence, memory.importance, memory.source_id,
             memory.supersedes_id, memory.created_at, memory.updated_at),
        )
        self._index(memory)
        self.conn.commit()
        return memory

    def get(self, memory_id: str) -> Memory | None:
        row = self.conn.execute("SELECT * FROM memory WHERE id = ?", (memory_id,)).fetchone()
        return _row_to_memory(row) if row else None

    def list(self, project_id: str, statuses: list[MemoryStatus] | None = None,
             limit: int = 200) -> list[Memory]:
        sql, params = "SELECT * FROM memory WHERE project_id = ?", [project_id]
        if statuses:
            sql += f" AND status IN ({','.join('?' * len(statuses))})"
            params += [s.value for s in statuses]
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        return [_row_to_memory(r) for r in self.conn.execute(sql, params)]

    def update(self, memory: Memory) -> Memory:
        memory.updated_at = now_iso()
        self.conn.execute(
            """UPDATE memory SET text=?, category=?, status=?, confidence=?, importance=?,
               supersedes_id=?, updated_at=? WHERE id=?""",
            (memory.text, memory.category.value, memory.status.value, memory.confidence,
             memory.importance, memory.supersedes_id, memory.updated_at, memory.id),
        )
        self._index(memory)
        self.conn.commit()
        return memory

    def set_status(self, memory_id: str, status: MemoryStatus) -> None:
        self.conn.execute("UPDATE memory SET status=?, updated_at=? WHERE id=?",
                          (status.value, now_iso(), memory_id))
        self.conn.commit()

    def search_keywords(self, project_id: str, keywords: list[str],
                        statuses: list[MemoryStatus] | None = None,
                        limit: int = 50) -> list[Memory]:
        if not keywords:
            return []
        fts_query = " OR ".join(f'"{kw}"' for kw in keywords)
        sql = """SELECT m.* FROM memory m
                 JOIN memory_fts f ON f.memory_id = m.id
                 WHERE m.project_id = ? AND memory_fts MATCH ?"""
        params: list = [project_id, fts_query]
        if statuses:
            sql += f" AND m.status IN ({','.join('?' * len(statuses))})"
            params += [s.value for s in statuses]
        sql += " ORDER BY bm25(memory_fts) LIMIT ?"
        params.append(limit)
        return [_row_to_memory(r) for r in self.conn.execute(sql, params)]

    def delete(self, memory_id: str) -> bool:
        """Hard delete. Keyword and FTS rows go with it."""
        self.conn.execute("UPDATE memory SET supersedes_id = NULL WHERE supersedes_id = ?",
                          (memory_id,))
        self.conn.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,))
        cur = self.conn.execute("DELETE FROM memory WHERE id = ?", (memory_id,))
        self.conn.commit()
        return cur.rowcount > 0
