"""OWNER: Member 1. Handles the `remember` tool. Plain functions, so they are easy to test."""
from __future__ import annotations

from ....container import Container
from ....shared.errors import InvalidRequestError
from ....shared.types import DecisionAction, RememberRequest, SourceKind
from ..utils.project import resolve_project_id


def handle_remember(c: Container, text: str, project_id: str | None = None,
                    agent: str = "unknown", source: str = "user_message") -> str:
    if not text.strip():
        raise InvalidRequestError("text must not be empty")
    try:
        kind = SourceKind(source)
    except ValueError:
        raise InvalidRequestError(f"source must be one of {[k.value for k in SourceKind]}")
    result = c.engine.remember(RememberRequest(text=text, project_id=resolve_project_id(project_id),
                                               agent=agent, source_kind=kind))
    if not result.decisions:
        return "Nothing worth remembering was found."
    labels = {DecisionAction.STORE: "stored", DecisionAction.UPDATE: "updated",
              DecisionAction.SKIP: "skipped", DecisionAction.ASK_USER: "needs your approval"}
    return "\n".join(f"- {labels[d.action]}: {d.fact.text} ({d.reason})" for d in result.decisions)
