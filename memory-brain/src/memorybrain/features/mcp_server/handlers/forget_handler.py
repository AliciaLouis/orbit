"""OWNER: Member 1. Handles the `forget` tool (the work itself is Member 2's DeletionService)."""
from __future__ import annotations

from ....container import Container
from ....shared.errors import InvalidRequestError
from ....shared.types import ForgetRequest
from ..utils.project import resolve_project_id


def handle_forget(c: Container, query: str | None = None, memory_id: str | None = None,
                  project_id: str | None = None) -> str:
    clean_query = query.strip() if isinstance(query, str) else ""
    clean_id = memory_id.strip() if isinstance(memory_id, str) else ""
    if not clean_query and not clean_id:
        raise InvalidRequestError("give a query or a memory_id")

    result = c.deletion.forget(
        ForgetRequest(
            project_id=resolve_project_id(project_id),
            query=clean_query or None,
            memory_id=clean_id or None,
        )
    )
    if not result.deleted_ids:
        return "Nothing matched, so nothing was deleted."
    noun = "memory" if len(result.deleted_ids) == 1 else "memories"
    return f"Deleted {len(result.deleted_ids)} {noun}: {', '.join(result.deleted_ids)}"
