"""SHARED CONTRACT: what each member's module must provide.

Rule: features depend on these Protocols, never on each other's concrete classes.
That is what lets four people work in parallel without blocking each other.
"""
from __future__ import annotations

from typing import Protocol

from .types import (
    ForgetRequest,
    ForgetResult,
    Memory,
    MemoryEvent,
    MemoryStatus,
    RecallRequest,
    RecallResult,
    RememberRequest,
    RememberResult,
    Source,
)


class MemoryRepository(Protocol):  # implemented by Member 2
    def add(self, memory: Memory) -> Memory: ...
    def get(self, memory_id: str) -> Memory | None: ...
    def list(self, project_id: str, statuses: list[MemoryStatus] | None = None,
             limit: int = 200) -> list[Memory]: ...
    def update(self, memory: Memory) -> Memory: ...
    def set_status(self, memory_id: str, status: MemoryStatus) -> None: ...
    def search_keywords(self, project_id: str, keywords: list[str],
                        statuses: list[MemoryStatus] | None = None,
                        limit: int = 50) -> list[Memory]: ...
    def delete(self, memory_id: str) -> bool: ...


class SourceRepository(Protocol):  # implemented by Member 2
    def add(self, source: Source) -> Source: ...
    def get(self, source_id: str) -> Source | None: ...
    def delete_if_orphan(self, source_id: str) -> bool: ...


class HistoryRepository(Protocol):  # implemented by Member 2
    def add(self, event: MemoryEvent) -> None: ...
    def list_for_memory(self, memory_id: str) -> list[MemoryEvent]: ...
    def list_for_project(self, project_id: str, limit: int = 100) -> list[MemoryEvent]: ...
    def redact_memory(self, memory_id: str) -> None: ...


class RememberService(Protocol):  # implemented by Member 3
    def remember(self, request: RememberRequest) -> RememberResult: ...


class RecallService(Protocol):  # implemented by Member 4
    def recall(self, request: RecallRequest) -> RecallResult: ...


class ForgetService(Protocol):  # implemented by Member 2
    def forget(self, request: ForgetRequest) -> ForgetResult: ...
