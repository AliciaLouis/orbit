"""OWNER: Member 1. Handles the `forget` tool (the work itself is Member 2's DeletionService)."""
from __future__ import annotations

from ....container import Container
from ....shared.errors import InvalidRequestError
from ....shared.types import ForgetRequest
from ..utils.project import resolve_project_id


def handle_forget(c: Container, query: str | None = None, memory_id: str | None = None,
                  project_id: str | None = None) -> str:
    if not query and not memory_id:
        raise InvalidRequestError("give a query or a memory_id")
    result = c.deletion.forget(ForgetRequest(project_id=resolve_project_id(project_id),
                                             query=query, memory_id=memory_id))
    if not result.deleted_ids:
        return "Nothing matched, so nothing was deleted."
    return f"Deleted {len(result.deleted_ids)} memory(ies): {', '.join(result.deleted_ids)}"
