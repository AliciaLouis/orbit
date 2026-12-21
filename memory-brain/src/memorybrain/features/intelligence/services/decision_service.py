"""OWNER: Member 3. The final call: store, update, skip, or ask the user.

TODO: add a 'too vague / not worth keeping' rule, and a rule for low confidence.
"""
from __future__ import annotations

from ....shared.types import DecisionAction, Memory, SourceKind


def decide(source_kind: SourceKind, duplicate: Memory | None,
           contradiction: Memory | None) -> tuple[DecisionAction, str]:
    if duplicate:
        return DecisionAction.SKIP, f"duplicate of memory {duplicate.id}"
    if source_kind == SourceKind.EXTERNAL:
        return DecisionAction.ASK_USER, "came from an untrusted source; needs approval"
    if contradiction:
        return DecisionAction.UPDATE, f"replaces older memory {contradiction.id}"
    return DecisionAction.STORE, "new fact"
