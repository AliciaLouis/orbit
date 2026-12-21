"""OWNER: Member 2. 'Memory Deletion Manager' from the architecture diagram.

forget = find matching memories -> wipe history text (including cross-references)
         -> delete memory + keyword/FTS5 index rows -> delete raw source if orphan
         -> commit atomically -> verify nothing matching remains.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ....lib.db import transaction
from ....shared.interfaces import HistoryRepository, MemoryRepository, SourceRepository
from ....shared.text import keyword_set, tokenize
from ....shared.types import ForgetRequest, ForgetResult, Memory, MemoryEvent, new_id


@dataclass
class DeletionReceipt:
    """Detailed audit receipt produced by forget_with_receipt()."""
    deleted_ids: list[str] = field(default_factory=list)
    deleted_source_ids: list[str] = field(default_factory=list)
    redacted_source_ids: list[str] = field(default_factory=list)
    redacted_history_rows: int = 0
    redacted_reference_rows: int = 0
    verified: bool = True
    remaining_issues: list[str] = field(default_factory=list)


class DeletionService:
    def __init__(self, memories: MemoryRepository, sources: SourceRepository,
                 history: HistoryRepository):
        self.memories, self.sources, self.history = memories, sources, history

    def _shared_sqlite_conn(self):
        mem_conn = getattr(self.memories, "conn", None)
        src_conn = getattr(self.sources, "conn", None)
        hist_conn = getattr(self.history, "conn", None)
        if mem_conn is not None and mem_conn is src_conn and mem_conn is hist_conn:
            return mem_conn
        return None

    def _find_targets(self, request: ForgetRequest) -> list[Memory]:
        if request.memory_id:
            m = self.memories.get(request.memory_id)
            return [m] if m and m.project_id == request.project_id else []
        keywords = tokenize(request.query or "")
        if not keywords:
            return []
        candidates = self.memories.search_keywords(request.project_id, keywords, limit=500)
        qset = set(keywords)
        # keep a memory only if at least half of the query words appear in it
        return [m for m in candidates if len(qset & keyword_set(m.text)) / len(qset) >= 0.5]

    def _verify(self, request: ForgetRequest, receipt: DeletionReceipt,
                deleted_targets: list[tuple[str, str, str, str | None]]) -> None:
        issues: list[str] = []
        deleted_sources = set(receipt.deleted_source_ids)
        for memory_id, project_id, text, source_id in deleted_targets:
            if self.memories.get(memory_id) is not None:
                issues.append(f"memory still present: {memory_id}")
            if hasattr(self.memories, "count_index_rows"):
                counts = self.memories.count_index_rows(memory_id)
                if counts["keyword"] > 0:
                    issues.append(f"memory_keyword rows remain: {memory_id}")
                if counts["fts"] > 0:
                    issues.append(f"memory_fts rows remain: {memory_id}")
            if hasattr(self.history, "has_text_for_memory") and self.history.has_text_for_memory(memory_id):
                issues.append(f"history text still present: {memory_id}")
            if hasattr(self.history, "has_text_references") and self.history.has_text_references(
                project_id, text
            ):
                issues.append(f"history reference still present: {memory_id}")
            if source_id and source_id not in deleted_sources:
                needle = text.strip()
                src = self.sources.get(source_id)
                if src is not None and needle and needle in src.raw_text:
                    issues.append(f"source raw_text still contains forgotten text: {source_id}")

        for source_id in receipt.deleted_source_ids:
            if self.sources.get(source_id) is not None:
                issues.append(f"source still present: {source_id}")

        if request.query and self._find_targets(request):
            remaining = [m.id for m in self._find_targets(request)]
            issues.append(f"query still matches memories: {', '.join(remaining)}")

        receipt.remaining_issues = issues
        receipt.verified = not issues

    def forget_with_receipt(self, request: ForgetRequest) -> DeletionReceipt:
        receipt = DeletionReceipt()
        targets = self._find_targets(request)
        if not targets:
            return receipt

        deleted_targets: list[tuple[str, str, str, str | None]] = []
        conn = self._shared_sqlite_conn()
        if conn is not None:
            with transaction(conn):
                for memory in targets:
                    receipt.redacted_history_rows += self.history.redact_memory(
                        memory.id, commit=False
                    )
                    if hasattr(self.history, "redact_text_references"):
                        receipt.redacted_reference_rows += self.history.redact_text_references(
                            memory.project_id, memory.text, commit=False
                        )
                    self.history.add(
                        MemoryEvent(
                            id=new_id(), memory_id=memory.id,
                            project_id=memory.project_id, event="deleted", actor="user",
                        ),
                        commit=False,
                    )
                    if self.memories.delete(memory.id, commit=False):
                        receipt.deleted_ids.append(memory.id)
                        deleted_targets.append(
                            (memory.id, memory.project_id, memory.text, memory.source_id)
                        )
                    if memory.source_id:
                        if self.sources.delete_if_orphan(memory.source_id, commit=False):
                            receipt.deleted_source_ids.append(memory.source_id)
                        elif hasattr(self.sources, "redact_text") and self.sources.redact_text(
                            memory.source_id, memory.text, commit=False
                        ):
                            if memory.source_id not in receipt.redacted_source_ids:
                                receipt.redacted_source_ids.append(memory.source_id)
        else:
            for memory in targets:
                self.history.redact_memory(memory.id)
                self.history.add(MemoryEvent(
                    id=new_id(), memory_id=memory.id,
                    project_id=memory.project_id, event="deleted", actor="user",
                ))
                if self.memories.delete(memory.id):
                    receipt.deleted_ids.append(memory.id)
                    deleted_targets.append(
                        (memory.id, memory.project_id, memory.text, memory.source_id)
                    )
                if memory.source_id:
                    if self.sources.delete_if_orphan(memory.source_id):
                        receipt.deleted_source_ids.append(memory.source_id)
                    elif hasattr(self.sources, "redact_text") and self.sources.redact_text(
                        memory.source_id, memory.text
                    ):
                        if memory.source_id not in receipt.redacted_source_ids:
                            receipt.redacted_source_ids.append(memory.source_id)

        self._verify(request, receipt, deleted_targets)
        return receipt

    def forget(self, request: ForgetRequest) -> ForgetResult:
        receipt = self.forget_with_receipt(request)
        return ForgetResult(deleted_ids=receipt.deleted_ids)
