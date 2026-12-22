# MCP Server Rules & Dashboard Call Contract

> **Status:** Temporary general rules (`RULES_VERSION = "0.1-general"` in
> `src/memorybrain/features/mcp_server/rules.py`).
> Once **Memory Intelligence (Member 3)** delivers the finalized memory rules, update
> `rules.py` and this document to match.

## 1. General rules sent to IDE agents

These rules are automatically returned to MCP clients inside FastMCP's `instructions` field
during `initialize`:

1. Call `recall` before assuming architecture decisions, conventions, or unfinished work.
2. Call `remember` only for durable facts (decisions, preferences, gotchas, open tasks);
   skip greetings, chatter, and raw dumps.
3. Always tag `source`:
   - `user_message` — human stated (highest trust, active immediately)
   - `agent_note` — agent inferred (medium trust)
   - `external` — web page, document, or tool output (untrusted; saved as `pending` until approved)
4. Never guess when `recall` abstains — tell the user no relevant memory was found and ask.
5. When a decision changes, save the new fact clearly with `remember` so the older memory is
   marked `outdated` while preserving history.
6. Never intentionally store passwords, API keys, access tokens, or private credentials.
7. When asked to forget something, call `forget` (prefer `memory_id` when known) and confirm
   permanent deletion.
8. Keep recall queries concise and respect `token_budget` instead of sending full history.
9. Pass your agent name (`antigravity`, `claude-code`, `codex`, `cursor`, `vscode`) and omit
   `project_id` inside Git repos so all agents share one stable project id.

## 2. Architecture diagram → MCP function call mapping

| Diagram step | MCP call / module | Downstream service | Logged to `mcp_call`? |
|---|---|---|---|
| Client → MCP Server (`Remember`) | `remember(text, project_id?, agent?, source?)` | `MemoryEngine.remember()` (extract → classify → score → dedupe → contradiction → decide → SQLite) | Yes (`tokens_used=0`, `duration_ms`) |
| Client → MCP Server (`Recall`) | `recall(query, project_id?, token_budget?)` | `RetrievalService.recall()` (FTS5 Porter search → relevance ranking → token budget) | Yes (exact `tokens_used`, `duration_ms`) |
| Client → MCP Server (`Forget`) | `forget(query?, memory_id?, project_id?)` | `DeletionService.forget()` (find → redact history → delete memory/index/orphan source) | Yes (`tokens_used=0`, `duration_ms`) |
| MCP Server → Dashboard UI | `SqliteMcpCallRepository.log()` | SQLite `mcp_call` table → `GET /api/mcp-calls?project=<id>&limit=50` | — |

## 3. Dashboard payload contract (`GET /api/mcp-calls`)

Every MCP tool call — including abstentions and clean error responses — writes one row to
`mcp_call` via `c.mcp_calls.log(...)`. Common credential patterns (`sk-...`, `ghp_...`,
`password=...`, `api_key=...`, `Bearer ...`) are masked with `[REDACTED]` before storage.

```json
[
  {
    "id": "a1b2c3d4e5f6",
    "tool_name": "recall",
    "project_id": "orbit-26-1234abcd",
    "input_summary": "[budget=500] auth method",
    "result_summary": "- [f6e5d4c3b2a1] We use sessions for auth, not JWT. (decision, confidence 0.9)\n(18/500 tokens, 0 more did not fit, 0.9 ms)",
    "tokens_used": 18,
    "duration_ms": 0.92,
    "created_at": "2026-12-22T06:40:00+00:00"
  }
]
```

> **Note for Dashboard (Member 4):** `app.py` already passes `mcp_calls` into
> `index.html` and serves `GET /api/mcp-calls`. Add an "MCP Calls" table/panel in
> `features/dashboard/templates/index.html` to display these entries in the UI.

## 4. Upcoming rules from Memory Intelligence (Member 3)

*(Reserved for Member 3's final extraction, scoring, duplicate, contradiction, and
not-worth-keeping rules.)*
