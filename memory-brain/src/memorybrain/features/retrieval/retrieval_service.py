"""OWNER: Member 4. 'Retrieval Engine': search -> rank -> token budget."""
from __future__ import annotations

from ...shared.interfaces import MemoryRepository
from ...shared.types import RecallRequest, RecallResult
from .services.ranking_service import rank
from .services.search_service import search
from .services.token_budget_service import fit_to_budget


class RetrievalService:
    def __init__(self, memories: MemoryRepository):
        self.memories = memories

    def recall(self, request: RecallRequest) -> RecallResult:
        candidates = search(self.memories, request.project_id, request.query)
        return fit_to_budget(rank(request.query, candidates), request.token_budget)
