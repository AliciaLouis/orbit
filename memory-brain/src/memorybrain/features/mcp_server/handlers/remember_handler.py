"""OWNER: Member 1. Handles the `remember` tool. Plain functions, so they are easy to test."""
from __future__ import annotations

from ....container import Container
from ....shared.errors import InvalidRequestError
from ....shared.types import DecisionAction, RememberRequest, SourceKind
from ..utils.project import resolve_project_id


def _format_decision(action: DecisionAction, text: str, reason: str,
                     memory_id: str | None = None,
                     replaced_memory_id: str | None = None) -> str:
    id_prefix = f"[{memory_id}] " if memory_id else ""
    if action == DecisionAction.STORE:
        return f"- stored: {id_prefix}{text} ({reason})"
    if action == DecisionAction.UPDATE:
        replaces = f"replaces {replaced_memory_id}; " if replaced_memory_id else ""
        return f"- updated: {id_prefix}{text} ({replaces}{reason})"
    if action == DecisionAction.ASK_USER:
        return (
            f"- needs your approval (pending, not recalled yet): "
            f"{id_prefix}{text} ({reason})"
        )
    return f"- skipped: {text} ({reason})"


def handle_remember(c: Container, text: str, project_id: str | None = None,
                    agent: str = "unknown", source: str = "user_message") -> str:
    if not isinstance(text, str) or not text.strip():
        raise InvalidRequestError("text must not be empty")
    normalized_source = source.strip().lower() if isinstance(source, str) else ""
    try:
        kind = SourceKind(normalized_source)
    except ValueError:
        valid = ", ".join(k.value for k in SourceKind)
        raise InvalidRequestError(f"source must be one of: {valid}") from None

    clean_agent = agent.strip() if isinstance(agent, str) and agent.strip() else "unknown"
    result = c.engine.remember(
        RememberRequest(
            text=text.strip(),
            project_id=resolve_project_id(project_id),
            agent=clean_agent,
            source_kind=kind,
        )
    )
    if not result.decisions:
        return "Nothing worth remembering was found."
    return "\n".join(
        _format_decision(
            action=d.action,
            text=d.fact.text,
            reason=d.reason,
            memory_id=d.memory.id if d.memory else None,
            replaced_memory_id=d.replaced_memory_id,
        )
        for d in result.decisions
    )
