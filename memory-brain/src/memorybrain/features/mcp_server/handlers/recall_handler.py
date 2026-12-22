"""OWNER: Member 1. Handles the `recall` tool."""
from __future__ import annotations

import time
from dataclasses import dataclass

from ....container import Container
from ....shared.errors import InvalidRequestError
from ....shared.types import RecallRequest
from ..utils.project import resolve_project_id


@dataclass(frozen=True)
class RecallOutcome:
    """Formatted tool output paired with measured cost metrics for dashboard logging."""
    text: str
    tokens_used: int
    token_budget: int
    dropped_for_budget: int
    duration_ms: float
    abstained: bool


def run_recall(c: Container, query: str, project_id: str | None = None,
               token_budget: int | None = None) -> RecallOutcome:
    if not isinstance(query, str) or not query.strip():
        raise InvalidRequestError("query must not be empty")
    budget = c.settings.default_token_budget if token_budget is None else token_budget
    if not isinstance(budget, int) or isinstance(budget, bool) or budget <= 0:
        raise InvalidRequestError("token_budget must be a positive integer")

    start = time.perf_counter()
    result = c.retrieval.recall(
        RecallRequest(
            query=query.strip(),
            project_id=resolve_project_id(project_id),
            token_budget=budget,
        )
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    if result.abstained:
        return RecallOutcome(
            text="No relevant memory found. Do not guess; ask the user.",
            tokens_used=result.tokens_used,
            token_budget=result.token_budget or budget,
            dropped_for_budget=result.dropped_for_budget,
            duration_ms=elapsed_ms,
            abstained=True,
        )

    lines = [
        f"- [{r.memory.id}] {r.memory.text} "
        f"({r.memory.category.value}, confidence {r.memory.confidence:.1f})"
        for r in result.memories
    ]
    lines.append(
        f"({result.tokens_used}/{result.token_budget} tokens, "
        f"{result.dropped_for_budget} more did not fit, {elapsed_ms:.1f} ms)"
    )
    return RecallOutcome(
        text="\n".join(lines),
        tokens_used=result.tokens_used,
        token_budget=result.token_budget,
        dropped_for_budget=result.dropped_for_budget,
        duration_ms=elapsed_ms,
        abstained=False,
    )


def handle_recall(c: Container, query: str, project_id: str | None = None,
                  token_budget: int | None = None) -> str:
    return run_recall(c, query, project_id, token_budget).text
