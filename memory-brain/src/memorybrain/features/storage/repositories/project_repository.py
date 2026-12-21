"""OWNER: Member 2."""
from __future__ import annotations

import sqlite3


class SqliteProjectRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def list_ids(self) -> list[str]:
        return [r["id"] for r in self.conn.execute("SELECT id FROM project ORDER BY created_at")]
