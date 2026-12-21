"""OWNER: Member 2. 'Memory Deletion Manager' from the architecture diagram.

forget = find matching memories -> wipe history text -> delete memory + index rows
         -> delete the raw source if nothing else uses it.

TODO (Member 2):
- add a verification step: after deleting, search again and confirm nothing matches
- return a receipt (what was removed from where)
"""
from __future__ import annotations

from ....shared.interfaces import HistoryRepository, MemoryRepository, SourceRepository
from ....shared.text import keyword_set, tokenize
from ....shared.types import ForgetRequest, ForgetResult, MemoryEvent, new_id


class DeletionService:
    def __init__(self, memories: MemoryRepository, sources: SourceRepository,
                 history: HistoryRepository):
        self.memories, self.sources, self.history = memories, sources, history

    def _find_targets(self, request: ForgetRequest):
        if request.memory_id:
            m = self.memories.get(request.memory_id)
            return [m] if m and m.project_id == request.project_id else []
        keywords = tokenize(request.query or "")
        if not keywords:
            return []
        candidates = self.memories.search_keywords(request.project_id, keywords, limit=20)
        qset = set(keywords)
        # keep a memory only if at least half of the query words appear in it
        return [m for m in candidates if len(qset & keyword_set(m.text)) / len(qset) >= 0.5]

    def forget(self, request: ForgetRequest) -> ForgetResult:
        result = ForgetResult()
        for memory in self._find_targets(request):
            self.history.redact_memory(memory.id)
            self.history.add(MemoryEvent(id=new_id(), memory_id=memory.id,
                                         project_id=memory.project_id, event="deleted",
                                         actor="user"))
            self.memories.delete(memory.id)
            if memory.source_id:
                self.sources.delete_if_orphan(memory.source_id)
            result.deleted_ids.append(memory.id)
        return result
