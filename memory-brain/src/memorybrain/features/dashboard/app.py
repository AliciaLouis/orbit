"""OWNER: Member 4. Minimal dashboard: view, approve, delete.

TODO (Member 4):
- memory detail page with sources and full history
- conflicts page (outdated memory -> the memory that replaced it)
- edit a memory's text
- filter by project and status
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from ...container import Container, build_container
from ...shared.types import MemoryEvent, MemoryStatus, new_id

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def create_app(container: Container | None = None) -> FastAPI:
    c = container or build_container()
    app = FastAPI(title="MemoryBrain dashboard")

    @app.get("/")
    def index(request: Request, project: str | None = None):
        projects = c.projects.list_ids()
        current = project or (projects[0] if projects else "default")
        memories = c.memories.list(current)
        mcp_calls = c.mcp_calls.list_recent(current, limit=25)
        return TEMPLATES.TemplateResponse(request, "index.html", {
            "projects": projects, "current": current, "memories": memories,
            "mcp_calls": mcp_calls})

    @app.get("/api/mcp-calls")
    def list_mcp_calls(project: str | None = None, limit: int = 50):
        calls = c.mcp_calls.list_recent(project, limit=limit)
        return [
            {
                "id": call.id,
                "tool_name": call.tool_name,
                "project_id": call.project_id,
                "input_summary": call.input_summary,
                "result_summary": call.result_summary,
                "tokens_used": call.tokens_used,
                "duration_ms": call.duration_ms,
                "created_at": call.created_at,
            }
            for call in calls
        ]

    @app.post("/memory/{memory_id}/delete")
    def delete(memory_id: str, project: str = "default"):
        from ...shared.types import ForgetRequest
        c.deletion.forget(ForgetRequest(project_id=project, memory_id=memory_id))
        return RedirectResponse(f"/?project={project}", status_code=303)

    @app.post("/memory/{memory_id}/approve")
    def approve(memory_id: str, project: str = "default"):
        memory = c.memories.get(memory_id)
        if memory and memory.status == MemoryStatus.PENDING:
            c.memories.set_status(memory_id, MemoryStatus.ACTIVE)
            c.history.add(MemoryEvent(id=new_id(), memory_id=memory_id,
                                      project_id=memory.project_id, event="approved",
                                      actor="user", new_text=memory.text))
        return RedirectResponse(f"/?project={project}", status_code=303)

    return app


def main() -> None:
    import uvicorn
    c = build_container()
    uvicorn.run(create_app(c), host="127.0.0.1", port=c.settings.dashboard_port)
