"""Member 1: tools exist and the handlers work end to end, including across a 'restart'."""
import asyncio

from memorybrain.config import Settings
from memorybrain.container import build_container
from memorybrain.features.mcp_server.handlers.forget_handler import handle_forget
from memorybrain.features.mcp_server.handlers.recall_handler import handle_recall
from memorybrain.features.mcp_server.handlers.remember_handler import handle_remember
from memorybrain.features.mcp_server.server import create_server


def test_server_exposes_three_tools(c):
    tools = asyncio.run(create_server(c).list_tools())
    assert {t.name for t in tools} == {"remember", "recall", "forget"}


def test_remember_survives_restart_then_forget(tmp_path):
    settings = Settings(db_path=str(tmp_path / "mem.db"))
    handle_remember(build_container(settings), "Tests run with pytest -x in CI.", "proj")
    restarted = build_container(settings)  # new container = new process
    assert "pytest" in handle_recall(restarted, "how do tests run in CI", "proj")
    handle_forget(restarted, query="tests run pytest CI", project_id="proj")
    assert "No relevant memory" in handle_recall(restarted, "how do tests run in CI", "proj")
