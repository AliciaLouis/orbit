# Connecting IDE Agents to MemoryBrain (MCP Server)

MemoryBrain runs locally over **stdio** using the Model Context Protocol (MCP) and exposes three
contracted tools:
- `remember(text, project_id?, agent?, source?)`
- `recall(query, project_id?, token_budget?)`
- `forget(query?, memory_id?, project_id?)`

Every call is logged to SQLite (`mcp_call`) and exposed to the dashboard via
`GET /api/mcp-calls?project=<id>&limit=50`. See [mcp-rules.md](mcp-rules.md) for the general
rules and payload schema.

## 1. Quick config generator (recommended)

Generate a ready-to-paste config for **any** supported IDE with the current Python interpreter
and a shared absolute database path:

```bash
python -m memorybrain.main --print-config antigravity
python -m memorybrain.main --print-config claude
python -m memorybrain.main --print-config codex
python -m memorybrain.main --print-config cursor
python -m memorybrain.main --print-config vscode
python -m memorybrain.main --print-config windsurf
```

Optionally pass `--db /abs/path/to/memorybrain.db` and `--token-budget 1500`.

> [!IMPORTANT]
> Always use one shared **absolute** `MEMORYBRAIN_DB` path so every IDE agent and every project
> folder reads and writes the same SQLite database. The generator defaults to
> `~/.memorybrain/memorybrain.db`.

### Environment variables and CLI flags

| Setting | Env var | CLI flag | Default |
|---|---|---|---|
| Database path | `MEMORYBRAIN_DB` | `--db` | `data/memorybrain.db` |
| Default recall budget | `MEMORYBRAIN_TOKEN_BUDGET` | `--token-budget` | `1500` |
| Dashboard port | `MEMORYBRAIN_DASHBOARD_PORT` | — | `8765` |
| Print IDE config | — | `--print-config <client>` | — |

## 2. How `project_id` is resolved

When an agent omits `project_id`, MemoryBrain resolves a stable id in this order:
1. Normalized Git `origin` remote URL (or first configured remote) as `<slug>-<hash8>` — identical
   across HTTPS/SSH URLs and folder renames, with embedded credentials stripped.
2. Git root commit hash (`git-<hash12>`) for local repos without remotes — survives folder renames.
3. Git top-level directory hash (for freshly initialized repos with no commits).
4. Current directory name + path hash (non-git fallback).

Pass `project_id` explicitly if you want multiple repos to share one memory space.

## 3. Client configurations

Replace `/path/to/.venv/bin/python` (or `C:/path/to/.venv/Scripts/python.exe` on Windows) with
the Python interpreter where `memorybrain` is installed (`pip install -e ".[dev]"`).

### Google Antigravity

1. Open **Plugins → Installed → MCP Servers** (or **Customizations**) and click
   **View raw config** to open `mcp_config.json`. *(In Antigravity CLI, run `/mcp`.)*
2. Paste the output of `python -m memorybrain.main --print-config antigravity`:

```json
{
  "mcpServers": {
    "memorybrain": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-m", "memorybrain.main"],
      "env": {
        "MEMORYBRAIN_DB": "/home/<you>/.memorybrain/memorybrain.db",
        "MEMORYBRAIN_TOKEN_BUDGET": "1500"
      },
      "disabled": false
    }
  }
}
```

### Claude Code

CLI setup:

```bash
claude mcp add memorybrain -e MEMORYBRAIN_DB="$HOME/.memorybrain/memorybrain.db" -- \
  /path/to/.venv/bin/python -m memorybrain.main
```

Or add `.mcp.json` using `python -m memorybrain.main --print-config claude`.

### OpenAI Codex CLI

CLI setup:

```bash
codex mcp add memorybrain --env MEMORYBRAIN_DB="$HOME/.memorybrain/memorybrain.db" -- \
  /path/to/.venv/bin/python -m memorybrain.main
```

Or append `python -m memorybrain.main --print-config codex` to `~/.codex/config.toml`.

### Cursor

Add `python -m memorybrain.main --print-config cursor` to `.cursor/mcp.json` (or global
`~/.cursor/mcp.json`).

### VS Code (GitHub Copilot)

Add `python -m memorybrain.main --print-config vscode` to `.vscode/mcp.json`:

```json
{
  "servers": {
    "memorybrain": {
      "type": "stdio",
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

### Windsurf

Add `python -m memorybrain.main --print-config windsurf` to Windsurf's `mcp_config.json`.

## 4. Two-agent hand-over test

1. Point **Agent 1** (e.g. Antigravity) and **Agent 2** (e.g. VS Code / Claude Code / Codex) at
   the same `MEMORYBRAIN_DB`.
2. In Agent 1, inside the same git repo, ask it to save a decision using
   `remember(..., agent="antigravity")`.
3. Open the dashboard (`MEMORYBRAIN_DB=... memorybrain-dashboard`, `http://127.0.0.1:8765`) and
   check both `/` and `/api/mcp-calls`.
4. In Agent 2, ask about that decision — it should call `recall` and receive the stored memory
   with token usage and latency.
5. Save an untrusted claim with `source="external"` and confirm it stays **pending** and is never
   returned by `recall` until approved in the dashboard.
6. Call `forget(memory_id="...")` and confirm it disappears from `recall` and the dashboard.

See [demo-checklist.md](demo-checklist.md) for the full success criteria.

## 5. Troubleshooting

- **JSON / protocol parse errors:** Never write `print()` output to stdout when running the MCP
  server. All logging in `main.py` and `server.py` goes to `stderr`.
- **Command not found / wrong Python:** Use the full path to your virtualenv's `python` binary
  (on Windows, `--print-config` fills in the exact `.venv/Scripts/python.exe` path automatically).
- **Memories don't show up across agents:** Verify both clients use the exact same `MEMORYBRAIN_DB`
  path and resolve to the same `project_id`.
- **Dashboard doesn't match MCP data:** Start the dashboard with the same `MEMORYBRAIN_DB`
  environment variable.
