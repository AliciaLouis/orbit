"""OWNER: Member 4. Keyword search over ACTIVE memories.

TODO (Member 4): add stemming, synonyms, or embeddings as a second signal.
"""
from __future__ import annotations

from ....shared.interfaces import MemoryRepository
from ....shared.text import tokenize
from ....shared.types import Memory, MemoryStatus


def search(memories: MemoryRepository, project_id: str, query: str, limit: int = 50) -> list[Memory]:
    return memories.search_keywords(project_id, tokenize(query),
                                    statuses=[MemoryStatus.ACTIVE], limit=limit)
