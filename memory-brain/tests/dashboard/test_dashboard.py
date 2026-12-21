"""Member 4: dashboard renders and can delete."""
from fastapi.testclient import TestClient

from memorybrain.features.dashboard.app import create_app
from memorybrain.shared.types import RememberRequest


def test_dashboard_lists_and_deletes(c):
    c.engine.remember(RememberRequest(text="We deploy from the main branch.", project_id="p"))
    client = TestClient(create_app(c))
    assert "deploy from the main branch" in client.get("/?project=p").text
    memory_id = c.memories.list("p")[0].id
    client.post(f"/memory/{memory_id}/delete?project=p")
    assert c.memories.list("p") == []
