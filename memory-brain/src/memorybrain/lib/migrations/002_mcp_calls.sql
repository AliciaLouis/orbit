CREATE TABLE IF NOT EXISTS mcp_call (
    id TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    project_id TEXT NOT NULL,
    input_summary TEXT NOT NULL,
    result_summary TEXT NOT NULL,
    tokens_used INTEGER NOT NULL DEFAULT 0,
    duration_ms REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_mcp_call_project_created
    ON mcp_call (project_id, created_at DESC);
