-- OWNER: Member 2. Keep every statement idempotent (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS project (
  id          TEXT PRIMARY KEY,
  name        TEXT,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source (
  id          TEXT PRIMARY KEY,
  project_id  TEXT NOT NULL REFERENCES project(id),
  kind        TEXT NOT NULL,          -- user_message | agent_note | external
  agent       TEXT,
  raw_text    TEXT NOT NULL,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory (
  id            TEXT PRIMARY KEY,
  project_id    TEXT NOT NULL REFERENCES project(id),
  text          TEXT NOT NULL,
  category      TEXT NOT NULL,
  status        TEXT NOT NULL,        -- active | outdated | pending
  confidence    REAL NOT NULL,
  importance    REAL NOT NULL,
  source_id     TEXT REFERENCES source(id),
  supersedes_id TEXT,                 -- plain text on purpose: no FK, so deletes stay simple
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_memory_project_status ON memory(project_id, status);

-- Simple inverted index. Deleting a memory MUST delete its rows here (ON DELETE CASCADE).
CREATE TABLE IF NOT EXISTS memory_keyword (
  memory_id  TEXT NOT NULL REFERENCES memory(id) ON DELETE CASCADE,
  keyword    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_keyword ON memory_keyword(keyword);

-- No FK on memory_id: history survives a delete, but its text is wiped (see redact_memory).
CREATE TABLE IF NOT EXISTS memory_event (
  id          TEXT PRIMARY KEY,
  memory_id   TEXT NOT NULL,
  project_id  TEXT NOT NULL,
  event       TEXT NOT NULL,
  actor       TEXT,
  old_text    TEXT,
  new_text    TEXT,
  at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_event_memory ON memory_event(memory_id);
