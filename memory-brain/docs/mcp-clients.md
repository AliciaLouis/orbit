# Connecting IDE Agents to MemoryBrain (MCP Server)

MemoryBrain runs locally over **stdio** using the Model Context Protocol (MCP) and exposes three tools:
- `remember(text, project_id?, agent?, source?)`
- `recall(query, project_id?, token_budget?)`
- `forget(query?, memory_id?, project_id?)`

## 1. Use one shared, absolute database path

> [!IMPORTANT]
> Set `MEMORYBRAIN_DB` (or `--db`) to an **absolute path** so every IDE agent and every project folder
> shares the same SQLite database. If you leave it as the relative default `data/memorybrain.db`,
> each agent working directory will create a separate database file.

Examples:
- **macOS / Linux:** `/home/<you>/.memorybrain/memorybrain.db`
- **Windows:** `C:/Users/<you>/.memorybrain/memorybrain.db`

(The tilde form `~/.memorybrain/memorybrain.db` is also expanded automatically.)

### Environment variables and CLI flags

| Setting | Env var | CLI flag | Default |
|---|---|---|---|
| Database path | `MEMORYBRAIN_DB` | `--db` | `data/memorybrain.db` |
| Default recall budget | `MEMORYBRAIN_TOKEN_BUDGET` | `--token-budget` | `1500` |
| Dashboard port | `MEMORYBRAIN_DASHBOARD_PORT` | — | `8765` |

## 2. How `project_id` is resolved

When an agent omits `project_id`, MemoryBrain resolves a stable id in this order:
1. Normalized Git `origin` remote URL (or first configured remote) as `<slug>-<hash8>` — identical across HTTPS/SSH URLs and folder renames, with embedded credentials stripped.
2. Git root commit hash (`git-<hash12>`) for local repos without remotes — also survives folder renames.
3. Git top-level directory hash (for freshly initialized repos with no commits).
4. Current directory name + path hash (non-git fallback).

Pass `project_id` explicitly if you want multiple repos to share one memory space.

## 3. Client configurations

Replace `/path/to/.venv/bin/python` (or `C:\\path\\to\\.venv\\Scripts\\python.exe` on Windows) with the Python interpreter where `memorybrain` is installed (`pip install -e ".[dev]"`).

### Claude Code

CLI setup:

```bash
claude mcp add memorybrain -e MEMORYBRAIN_DB="$HOME/.memorybrain/memorybrain.db" -- \
  /path/to/.venv/bin/python -m memorybrain.main
```

Or add `.mcp.json` to your workspace:

```json
{
  "mcpServers": {
    "memorybrain": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-m", "memorybrain.main"],
      "env": {
        "MEMORYBRAIN_DB": "/home/<you>/.memorybrain/memorybrain.db",
        "MEMORYBRAIN_TOKEN_BUDGET": "1500"
      }
    }
  }
}
```

### OpenAI Codex CLI

CLI setup:

```bash
codex mcp add memorybrain --env MEMORYBRAIN_DB="$HOME/.memorybrain/memorybrain.db" -- \
  /path/to/.venv/bin/python -m memorybrain.main
```

Or in `~/.codex/config.toml`:

```toml
[mcp_servers.memorybrain]
command = "/path/to/.venv/bin/python"
args = ["-m", "memorybrain.main"]

[mcp_servers.memorybrain.env]
MEMORYBRAIN_DB = "/home/<you>/.memorybrain/memorybrain.db"
MEMORYBRAIN_TOKEN_BUDGET = "1500"
```

### Cursor

Add `.cursor/mcp.json` (or global `~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "memorybrain": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-m", "memorybrain.main"],
      "env": {
        "MEMORYBRAIN_DB": "/home/<you>/.memorybrain/memorybrain.db"
      }
    }
  }
}
```

### VS Code (GitHub Copilot)

Add `.vscode/mcp.json`:

```json
{
  "servers": {
    "memorybrain": {
      "type": "stdio",
      "command": "/path/to/.venv/bin/python",
      "args": ["-m", "memorybrain.main"],
      "env": {
        "MEMORYBRAIN_DB": "/home/<you>/.memorybrain/memorybrain.db"
      }
    }
  }
}
```

## 4. Two-agent hand-over test

1. Point **Agent 1** (e.g. Claude Code) and **Agent 2** (e.g. Codex) at the same `MEMORYBRAIN_DB`.
2. In Agent 1, inside the same git repo, ask it to save a decision using `remember(..., agent="claude-code")`.
3. Confirm it appears in the dashboard (`MEMORYBRAIN_DB=... memorybrain-dashboard`, `http://127.0.0.1:8765`).
4. In Agent 2, ask about that decision — it should call `recall` and receive the stored memory with token usage and latency.
5. Save an untrusted claim with `source="external"` and confirm it stays **pending** and is never returned by `recall` until approved in the dashboard.
6. Call `forget(memory_id="...")` and confirm it disappears from `recall` and the dashboard.

See [demo-checklist.md](demo-checklist.md) for the full success criteria.

## 5. Troubleshooting

- **JSON / protocol parse errors:** Never write `print()` output to stdout inside the MCP server. All logging in `main.py` and `server.py` goes to `stderr`.
- **Command not found / wrong Python:** Use the full path to your virtualenv's `python` binary (or `memorybrain-mcp` script).
- **Memories don't show up across agents:** Verify both clients use the exact same `MEMORYBRAIN_DB` path and are running inside repos that resolve to the same `project_id`.
- **Dashboard doesn't match MCP data:** Start the dashboard with the same `MEMORYBRAIN_DB` environment variable.
