"""OWNER: Member 2. SQLite implementation of MemoryRepository.

Maintains both the FTS5 index (memory_fts) for ranked keyword search and the
legacy inverted index (memory_keyword) for backward compatibility.
"""
from __future__ import annotations

import sqlite3

from ....lib.db import ensure_project
from ....shared.errors import InvalidRequestError, NotFoundError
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


def _validate_score(name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0.0 and 1.0, got {value!r}")


def _escape_fts_term(term: str) -> str:
    return '"' + term.replace('"', '""') + '"'


def _normalize_keywords(keywords: list[str]) -> list[str]:
    seen: set[str] = set()
    normalized: list[str] = []
    for kw in keywords:
        term = kw.strip().lower()
        if term and term not in seen:
            seen.add(term)
            normalized.append(term)
    return normalized


class SqliteMemoryRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def _index(self, memory: Memory) -> None:
        self.conn.execute("DELETE FROM memory_keyword WHERE memory_id = ?", (memory.id,))
        self.conn.executemany(
            "INSERT OR IGNORE INTO memory_keyword (memory_id, keyword) VALUES (?, ?)",
            [(memory.id, kw) for kw in keyword_set(memory.text)],
        )
        self.conn.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory.id,))
        self.conn.execute(
            "INSERT INTO memory_fts (memory_id, project_id, text) VALUES (?, ?, ?)",
            (memory.id, memory.project_id, memory.text),
        )

    def add(self, memory: Memory) -> Memory:
        _validate_score("confidence", memory.confidence)
        _validate_score("importance", memory.importance)
        if memory.source_id is not None:
            src_row = self.conn.execute(
                "SELECT project_id FROM source WHERE id = ?", (memory.source_id,)
            ).fetchone()
            if src_row is not None and src_row["project_id"] != memory.project_id:
                raise InvalidRequestError(
                    f"source {memory.source_id} belongs to project "
                    f"{src_row['project_id']!r}, not {memory.project_id!r}"
                )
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
             limit: int = 200, offset: int = 0,
             min_confidence: float | None = None) -> list[Memory]:
        if limit < 0 or offset < 0:
            raise ValueError("limit and offset must be non-negative")
        if min_confidence is not None:
            _validate_score("min_confidence", min_confidence)
        sql, params = "SELECT * FROM memory WHERE project_id = ?", [project_id]
        if statuses:
            sql += f" AND status IN ({','.join('?' * len(statuses))})"
            params += [s.value for s in statuses]
        if min_confidence is not None:
            sql += " AND confidence >= ?"
            params.append(min_confidence)
        sql += " ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        return [_row_to_memory(r) for r in self.conn.execute(sql, params)]

    def update(self, memory: Memory) -> Memory:
        _validate_score("confidence", memory.confidence)
        _validate_score("importance", memory.importance)
        memory.updated_at = now_iso()
        cur = self.conn.execute(
            """UPDATE memory SET text=?, category=?, status=?, confidence=?, importance=?,
               supersedes_id=?, updated_at=? WHERE id=?""",
            (memory.text, memory.category.value, memory.status.value, memory.confidence,
             memory.importance, memory.supersedes_id, memory.updated_at, memory.id),
        )
        if cur.rowcount == 0:
            raise NotFoundError(f"memory not found: {memory.id}")
        self._index(memory)
        self.conn.commit()
        return memory

    def set_status(self, memory_id: str, status: MemoryStatus) -> None:
        cur = self.conn.execute("UPDATE memory SET status=?, updated_at=? WHERE id=?",
                                (status.value, now_iso(), memory_id))
        if cur.rowcount == 0:
            raise NotFoundError(f"memory not found: {memory_id}")
        self.conn.commit()

    def search_keywords(self, project_id: str, keywords: list[str],
                        statuses: list[MemoryStatus] | None = None,
                        limit: int = 50) -> list[Memory]:
        terms = _normalize_keywords(keywords)
        if not terms or limit <= 0:
            return []
        match_expr = " OR ".join(_escape_fts_term(term) for term in terms)
        sql = """SELECT m.* FROM memory_fts f
                 JOIN memory m ON m.id = f.memory_id
                 WHERE memory_fts MATCH ? AND m.project_id = ?"""
        params: list = [match_expr, project_id]
        if statuses:
            sql += f" AND m.status IN ({','.join('?' * len(statuses))})"
            params += [s.value for s in statuses]
        sql += " ORDER BY bm25(memory_fts), m.updated_at DESC, m.rowid DESC LIMIT ?"
        params.append(limit)
        return [_row_to_memory(r) for r in self.conn.execute(sql, params)]

    def count_index_rows(self, memory_id: str) -> dict[str, int]:
        """Count remaining index entries for a memory across keyword and FTS5 tables."""
        keyword_count = self.conn.execute(
            "SELECT COUNT(*) FROM memory_keyword WHERE memory_id = ?", (memory_id,)
        ).fetchone()[0]
        fts_count = self.conn.execute(
            "SELECT COUNT(*) FROM memory_fts WHERE memory_id = ?", (memory_id,)
        ).fetchone()[0]
        return {"keyword": keyword_count, "fts": fts_count}

    def delete(self, memory_id: str, *, commit: bool = True) -> bool:
        """Hard delete. Keyword rows cascade, FTS5 row is deleted explicitly."""
        self.conn.execute("UPDATE memory SET supersedes_id = NULL WHERE supersedes_id = ?",
                          (memory_id,))
        self.conn.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,))
        cur = self.conn.execute("DELETE FROM memory WHERE id = ?", (memory_id,))
        if commit:
            self.conn.commit()
        return cur.rowcount > 0
