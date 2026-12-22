"""OWNER: Member 3. 'Memory Intelligence Engine' from the architecture diagram.

remember(): extract -> classify -> score -> duplicate? -> contradiction? -> decide -> write.
Depends only on repository Protocols from shared/interfaces.py.
"""
from __future__ import annotations

from ...shared.interfaces import HistoryRepository, MemoryRepository, SourceRepository
from ...shared.types import (
    DecisionAction,
    Memory,
    MemoryDecision,
    MemoryEvent,
    MemoryStatus,
    RememberRequest,
    RememberResult,
    Source,
    new_id,
)
from .services.classification_service import classify
from .services.contradiction_service import find_contradiction
from .services.decision_service import decide
from .services.duplicate_service import find_duplicate
from .services.extraction_service import extract_facts
from .services.scoring_service import score_confidence, score_importance


class MemoryEngine:
    def __init__(self, memories: MemoryRepository, sources: SourceRepository,
                 history: HistoryRepository):
        self.memories, self.sources, self.history = memories, sources, history

    def remember(self, request: RememberRequest) -> RememberResult:
        source = self.sources.add(Source(id=new_id(), project_id=request.project_id,
                                         kind=request.source_kind, agent=request.agent,
                                         raw_text=request.text))
        result = RememberResult()
        for fact in extract_facts(request.text):
            fact.category = classify(fact.text)
            fact.importance = score_importance(fact.category)
            fact.confidence = score_confidence(request.source_kind, fact.text)

            existing = self.memories.list(
                request.project_id,
                [MemoryStatus.ACTIVE, MemoryStatus.PENDING],
                limit=500,
            )
            duplicate = find_duplicate(fact.text, existing)
            contradiction = find_contradiction(fact, existing)
            action, reason = decide(
                request.source_kind, duplicate, contradiction, fact.text
            )
            decision = MemoryDecision(action=action, fact=fact, reason=reason)

            if action in (DecisionAction.STORE, DecisionAction.UPDATE, DecisionAction.ASK_USER):
                pending = action == DecisionAction.ASK_USER
                memory = self.memories.add(Memory(
                    id=new_id(), project_id=request.project_id, text=fact.text,
                    category=fact.category,
                    status=MemoryStatus.PENDING if pending else MemoryStatus.ACTIVE,
                    confidence=fact.confidence, importance=fact.importance,
                    source_id=source.id,
                    supersedes_id=contradiction.id if action == DecisionAction.UPDATE else None))
                decision.memory = memory
                self.history.add(MemoryEvent(id=new_id(), memory_id=memory.id,
                                             project_id=memory.project_id,
                                             event="pending" if pending else "created",
                                             actor=request.agent, new_text=memory.text))
                if action == DecisionAction.UPDATE and contradiction:
                    self.memories.set_status(contradiction.id, MemoryStatus.OUTDATED)
                    self.history.add(MemoryEvent(id=new_id(), memory_id=contradiction.id,
                                                 project_id=memory.project_id, event="outdated",
                                                 actor=request.agent,
                                                 old_text=contradiction.text,
                                                 new_text=memory.text))
                    decision.replaced_memory_id = contradiction.id
            result.decisions.append(decision)
        return result
