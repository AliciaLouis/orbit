"""OWNER: Member 1. Generate ready-to-paste MCP client configs for IDEs and agents."""
from __future__ import annotations

import json
import sys
from pathlib import Path

SUPPORTED_CLIENTS: tuple[str, ...] = (
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "vscode",
    "windsurf",
)


def default_shared_db_path() -> str:
    """Return a consistent absolute SQLite path shared across all IDE agents."""
    return str((Path.home() / ".memorybrain" / "memorybrain.db").resolve())


def _normalize_path(path: str) -> str:
    return str(Path(path).expanduser().resolve()).replace("\\", "/")


def _server_entry(
    python_path: str,
    db_path: str,
    token_budget: int,
    *,
    include_type: bool = False,
    include_disabled: bool = False,
) -> dict[str, object]:
    entry: dict[str, object] = {}
    if include_type:
        entry["type"] = "stdio"
    entry["command"] = _normalize_path(python_path)
    entry["args"] = ["-m", "memorybrain.main"]
    entry["env"] = {
        "MEMORYBRAIN_DB": _normalize_path(db_path),
        "MEMORYBRAIN_TOKEN_BUDGET": str(token_budget),
    }
    if include_disabled:
        entry["disabled"] = False
    return entry


def render_client_config(
    client: str,
    *,
    python_path: str | None = None,
    db_path: str | None = None,
    token_budget: int = 1500,
) -> str:
    """Render a JSON or TOML MCP configuration snippet for the requested IDE client."""
    target = client.strip().lower()
    if target not in SUPPORTED_CLIENTS:
        valid = ", ".join(SUPPORTED_CLIENTS)
        raise ValueError(f"Unsupported client '{client}'. Choose one of: {valid}")

    py = python_path or sys.executable
    db = db_path or default_shared_db_path()

    if target == "codex":
        py_norm = _normalize_path(py)
        db_norm = _normalize_path(db)
        return "\n".join([
            "[mcp_servers.memorybrain]",
            f'command = "{py_norm}"',
            'args = ["-m", "memorybrain.main"]',
            "",
            "[mcp_servers.memorybrain.env]",
            f'MEMORYBRAIN_DB = "{db_norm}"',
            f'MEMORYBRAIN_TOKEN_BUDGET = "{token_budget}"',
        ])

    if target == "vscode":
        payload = {
            "servers": {
                "memorybrain": _server_entry(py, db, token_budget, include_type=True),
            }
        }
        return json.dumps(payload, indent=2)

    payload = {
        "mcpServers": {
            "memorybrain": _server_entry(
                py,
                db,
                token_budget,
                include_disabled=(target in {"antigravity", "windsurf"}),
            ),
        }
    }
    return json.dumps(payload, indent=2)
