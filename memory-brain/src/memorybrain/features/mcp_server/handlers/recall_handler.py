"""OWNER: Member 1. Handles the `recall` tool."""
from __future__ import annotations

from ....container import Container
from ....shared.types import RecallRequest
from ..utils.project import resolve_project_id


def handle_recall(c: Container, query: str, project_id: str | None = None,
                  token_budget: int | None = None) -> str:
    result = c.retrieval.recall(RecallRequest(
        query=query, project_id=resolve_project_id(project_id),
        token_budget=token_budget or c.settings.default_token_budget))
    if result.abstained:
        return "No relevant memory found. Do not guess; ask the user."
    lines = [f"- [{r.memory.id}] {r.memory.text} "
             f"({r.memory.category.value}, confidence {r.memory.confidence:.1f})"
             for r in result.memories]
    lines.append(f"({result.tokens_used}/{result.token_budget} tokens, "
                 f"{result.dropped_for_budget} more did not fit)")
    return "\n".join(lines)
