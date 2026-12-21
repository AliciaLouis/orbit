"""OWNER: Member 4. Fit ranked memories into a token budget.

TODO: report savings against a full-history baseline (needed for the final demo).
"""
from __future__ import annotations

from ....shared.text import estimate_tokens
from ....shared.types import RecalledMemory, RecallResult


def fit_to_budget(ranked: list[RecalledMemory], budget: int) -> RecallResult:
    chosen, used = [], 0
    for item in ranked:
        cost = estimate_tokens(item.memory.text)
        if used + cost > budget:
            continue
        chosen.append(item)
        used += cost
    return RecallResult(memories=chosen, tokens_used=used, token_budget=budget,
                        dropped_for_budget=len(ranked) - len(chosen))
