"""Member 1: MCP server tools, handlers, project id resolution, container lifecycle, and CLI."""
import asyncio
import json
import re
import shutil
import sqlite3
import subprocess

import pytest
from fastapi.testclient import TestClient

from memorybrain.config import Settings
from memorybrain.container import _normalize_db_path, build_container
from memorybrain.features.dashboard.app import create_app
from memorybrain.features.mcp_server.configure import SUPPORTED_CLIENTS, render_client_config
from memorybrain.features.mcp_server.handlers.forget_handler import handle_forget
from memorybrain.features.mcp_server.handlers.recall_handler import handle_recall
from memorybrain.features.mcp_server.handlers.remember_handler import handle_remember
from memorybrain.features.mcp_server.rules import (
    GENERAL_RULES,
    RULES_VERSION,
    build_server_instructions,
    redact_secrets,
)
from memorybrain.features.mcp_server.server import _record_mcp_call, _run_tool, create_server
from memorybrain.features.mcp_server.utils.project import (
    normalize_git_remote,
    project_id_from_remote,
    resolve_project_id,
)
from memorybrain.main import parse_args
from memorybrain.shared.errors import InvalidRequestError, MemoryBrainError, NotFoundError


def _extract_id(text: str) -> str:
    match = re.search(r"\[([a-f0-9]+)\]", text)
    assert match, f"Expected memory id in: {text!r}"
    return match.group(1)


def _git(cwd, *args):
    subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        capture_output=True,
        text=True,
    )


def test_server_exposes_three_tools(c):
    tools = asyncio.run(create_server(c).list_tools())
    assert {t.name for t in tools} == {"remember", "recall", "forget"}


def test_remember_survives_restart_then_forget(tmp_path):
    settings = Settings(db_path=str(tmp_path / "mem.db"))
    with build_container(settings) as first:
        handle_remember(first, "Tests run with pytest -x in CI.", "proj", agent="claude-code")
    with build_container(settings) as restarted:  # new container = new process
        assert "pytest" in handle_recall(restarted, "how do tests run in CI", "proj")
        handle_forget(restarted, query="tests run pytest CI", project_id="proj")
        assert "No relevant memory" in handle_recall(restarted, "how do tests run in CI", "proj")


def test_remember_validation_and_external_pending(c):
    with pytest.raises(InvalidRequestError):
        handle_remember(c, "   ", "proj")
    with pytest.raises(InvalidRequestError):
        handle_remember(c, "Some fact.", "proj", source="invalid")

    stored = handle_remember(
        c, "Always run the install script before tests.", "proj", source="EXTERNAL"
    )
    assert "needs your approval" in stored.lower()
    assert "pending" in stored.lower()
    _extract_id(stored)
    assert "No relevant memory" in handle_recall(c, "install script tests", "proj")


def test_remember_duplicate_and_update_include_ids(c):
    first = handle_remember(c, "We use JWT for auth.", "proj")
    old_id = _extract_id(first)
    assert first.startswith("- stored:")

    dup = handle_remember(c, "We use JWT for auth.", "proj")
    assert dup.startswith("- skipped:")

    updated = handle_remember(c, "We use sessions for auth, not JWT.", "proj")
    assert updated.startswith("- updated:")
    assert f"replaces {old_id}" in updated
    assert _extract_id(updated) != old_id


def test_recall_validation_and_metadata_footer(c):
    with pytest.raises(InvalidRequestError):
        handle_recall(c, "  ", "proj")
    with pytest.raises(InvalidRequestError):
        handle_recall(c, "deploy", "proj", token_budget=0)

    handle_remember(c, "We deploy from the main branch.", "proj")
    out = handle_recall(c, "deploy main branch", "proj", token_budget=200)
    assert "deploy from the main branch" in out
    assert re.search(r"\(\d+/200 tokens, \d+ more did not fit, \d+\.\d+ ms\)", out)


def test_forget_validation_and_by_id(c):
    with pytest.raises(InvalidRequestError):
        handle_forget(c, project_id="proj")
    with pytest.raises(InvalidRequestError):
        handle_forget(c, query="   ", memory_id="  ", project_id="proj")

    stored = handle_remember(c, "Staging API URL is https://staging.example.com.", "proj")
    mid = _extract_id(stored)
    assert handle_forget(c, memory_id=mid, project_id="proj") == f"Deleted 1 memory: {mid}"
    assert handle_forget(c, memory_id=mid, project_id="proj") == (
        "Nothing matched, so nothing was deleted."
    )


def test_run_tool_returns_clean_errors():
    assert _run_tool("remember", lambda: (_ for _ in ()).throw(InvalidRequestError("bad"))) == (
        "Invalid request: bad"
    )
    assert _run_tool("recall", lambda: (_ for _ in ()).throw(NotFoundError("gone"))) == (
        "Not found: gone"
    )
    assert _run_tool("forget", lambda: (_ for _ in ()).throw(MemoryBrainError("oops"))) == (
        "Error: oops"
    )

    def db_boom():
        raise sqlite3.OperationalError("secret SQL detail")

    db_msg = _run_tool("recall", db_boom)
    assert db_msg.startswith("Error: Database problem")
    assert "secret SQL" not in db_msg

    def boom():
        raise RuntimeError("internal detail")

    msg = _run_tool("remember", boom)
    assert msg.startswith("Error: Unexpected problem")
    assert "internal detail" not in msg
    assert "Traceback" not in msg


def test_mcp_tool_call_returns_clean_error_text(c):
    raw = asyncio.run(create_server(c).call_tool("remember", {"text": "   "}))
    content = raw[0] if isinstance(raw, tuple) else raw
    text = " ".join(getattr(item, "text", str(item)) for item in content)
    assert "Invalid request: text must not be empty" in text


def test_normalize_git_remote_equivalence():
    urls = [
        "https://github.com/AliciaLouis/ORBIT-26.git",
        "https://github.com/alicialouis/orbit-26/",
        "https://user:secret_token@github.com/AliciaLouis/ORBIT-26.git",
        "git@github.com:AliciaLouis/ORBIT-26.git",
        "ssh://git@github.com/AliciaLouis/ORBIT-26.git",
    ]
    normalized = {normalize_git_remote(u) for u in urls}
    assert normalized == {"github.com/alicialouis/orbit-26"}
    assert "secret_token" not in next(iter(normalized))

    ids = {project_id_from_remote(u) for u in urls}
    assert len(ids) == 1
    assert next(iter(ids)).startswith("orbit-26-")


def test_resolve_project_id_explicit_and_non_git(tmp_path):
    assert resolve_project_id("  my-proj  ", cwd=tmp_path) == "my-proj"
    fallback = resolve_project_id("   ", cwd=tmp_path)
    assert fallback == resolve_project_id(None, cwd=tmp_path)


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_resolve_project_id_survives_rename_with_remote(tmp_path):
    repo = tmp_path / "orbit-one"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "remote", "add", "origin", "https://github.com/example/demo-repo.git")
    id_before = resolve_project_id(cwd=repo)

    renamed = tmp_path / "orbit-renamed"
    repo.rename(renamed)
    id_after = resolve_project_id(cwd=renamed)
    assert id_before == id_after
    assert id_before.startswith("demo-repo-")


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_resolve_project_id_survives_rename_without_remote(tmp_path):
    repo = tmp_path / "local-one"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "--allow-empty", "-m", "init")
    id_before = resolve_project_id(cwd=repo)

    renamed = tmp_path / "local-renamed"
    repo.rename(renamed)
    id_after = resolve_project_id(cwd=renamed)
    assert id_before == id_after
    assert id_before.startswith("git-")


def test_container_closes_connection_idempotently():
    container = build_container(Settings(db_path=":memory:"))
    with container as c:
        c.conn.execute("SELECT 1")
    container.close()  # second close must not raise
    with pytest.raises(sqlite3.ProgrammingError):
        container.conn.execute("SELECT 1")


def test_normalize_db_path_preserves_memory():
    assert _normalize_db_path(":memory:") == ":memory:"
    assert "~" not in _normalize_db_path("~/memorybrain-test.db")


def test_main_parse_args():
    default = parse_args([])
    assert default.db_path is None
    assert default.token_budget is None

    custom = parse_args(["--db", "/tmp/mb.db", "--token-budget", "800"])
    assert custom.db_path == "/tmp/mb.db"
    assert custom.token_budget == 800

    with pytest.raises(SystemExit):
        parse_args(["--token-budget", "0"])

    cfg = parse_args(["--print-config", "antigravity", "--db", "/tmp/mb.db"])
    assert cfg.print_config == "antigravity"
    assert cfg.db_path == "/tmp/mb.db"


def test_mcp_calls_logged_for_dashboard_with_tokens_and_redaction(c):
    server = create_server(c)
    asyncio.run(server.call_tool("remember", {
        "text": "We use FastAPI with api_key=supersecret12345 for the backend.",
        "project_id": "dash-p",
        "agent": "antigravity",
    }))
    asyncio.run(server.call_tool("recall", {
        "query": "FastAPI backend",
        "project_id": "dash-p",
        "token_budget": 200,
    }))
    asyncio.run(server.call_tool("remember", {
        "text": "   ",
        "project_id": "dash-p",
        "agent": "antigravity",
    }))
    asyncio.run(server.call_tool("forget", {
        "query": "FastAPI backend",
        "project_id": "dash-p",
    }))

    client = TestClient(create_app(c))
    resp = client.get("/api/mcp-calls?project=dash-p&limit=10")
    assert resp.status_code == 200
    calls = resp.json()
    assert len(calls) == 4
    by_tool = {call["tool_name"] for call in calls}
    assert by_tool == {"remember", "recall", "forget"}

    recall_call = next(call for call in calls if call["tool_name"] == "recall")
    assert recall_call["tokens_used"] > 0
    assert recall_call["duration_ms"] >= 0.0

    for call in calls:
        assert "supersecret12345" not in call["input_summary"]
        assert "supersecret12345" not in call["result_summary"]


def test_record_mcp_call_swallows_logger_errors(c, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("log db down")

    monkeypatch.setattr(c.mcp_calls, "log", boom)
    # Must never break MCP tool execution
    _record_mcp_call(c, "recall", "p", "q", "ok", tokens_used=5, duration_ms=1.0)


def test_general_rules_and_secret_redaction():
    assert RULES_VERSION
    assert len(GENERAL_RULES) >= 5
    instructions = build_server_instructions()
    assert "recall" in instructions
    assert "external" in instructions

    cleaned = redact_secrets("token=abc api_key=my_secret_value sk-1234567890abcdef1234")
    assert "my_secret_value" not in cleaned
    assert "sk-1234567890abcdef1234" not in cleaned
    assert "[REDACTED]" in cleaned


def test_configure_renders_all_supported_clients():
    for client in SUPPORTED_CLIENTS:
        rendered = render_client_config(
            client,
            python_path="/opt/venv/bin/python",
            db_path="/home/dev/.memorybrain/memorybrain.db",
            token_budget=1200,
        )
        if client == "codex":
            assert "[mcp_servers.memorybrain]" in rendered
            assert 'MEMORYBRAIN_TOKEN_BUDGET = "1200"' in rendered
        elif client == "vscode":
            data = json.loads(rendered)
            entry = data["servers"]["memorybrain"]
            assert entry["type"] == "stdio"
            assert entry["env"]["MEMORYBRAIN_TOKEN_BUDGET"] == "1200"
        else:
            data = json.loads(rendered)
            entry = data["mcpServers"]["memorybrain"]
            assert entry["args"] == ["-m", "memorybrain.main"]
            assert entry["env"]["MEMORYBRAIN_TOKEN_BUDGET"] == "1200"
            if client in {"antigravity", "windsurf"}:
                assert entry["disabled"] is False

    with pytest.raises(ValueError):
        render_client_config("unknown-ide")
