"""OWNER: Member 1. Builds every service once and wires them together.

The MCP server and the dashboard both use this, so 'remember/recall/forget' behave the same
everywhere.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from .config import Settings
from .features.intelligence.memory_engine import MemoryEngine
from .features.retrieval.retrieval_service import RetrievalService
from .features.storage.repositories.history_repository import SqliteHistoryRepository
from .features.storage.repositories.mcp_call_repository import SqliteMcpCallRepository
from .features.storage.repositories.memory_repository import SqliteMemoryRepository
from .features.storage.repositories.project_repository import SqliteProjectRepository
from .features.storage.repositories.source_repository import SqliteSourceRepository
from .features.storage.services.deletion_service import DeletionService
from .lib.db import connect, init_db


@dataclass
class Container:
    settings: Settings
    conn: sqlite3.Connection
    memories: SqliteMemoryRepository
    sources: SqliteSourceRepository
    history: SqliteHistoryRepository
    projects: SqliteProjectRepository
    mcp_calls: SqliteMcpCallRepository
    engine: MemoryEngine
    retrieval: RetrievalService
    deletion: DeletionService


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or Settings.from_env()
    conn = connect(settings.db_path)
    init_db(conn)
    memories = SqliteMemoryRepository(conn)
    sources = SqliteSourceRepository(conn)
    history = SqliteHistoryRepository(conn)
    return Container(
        settings=settings, conn=conn, memories=memories, sources=sources, history=history,
        projects=SqliteProjectRepository(conn),
        mcp_calls=SqliteMcpCallRepository(conn),
        engine=MemoryEngine(memories, sources, history),
        retrieval=RetrievalService(memories),
        deletion=DeletionService(memories, sources, history),
    )
