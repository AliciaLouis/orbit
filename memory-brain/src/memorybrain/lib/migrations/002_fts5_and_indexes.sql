-- OWNER: Member 2. Idempotent migration adding FTS5 search index and missing indexes.
-- Keeps memory_keyword for backward compatibility.

CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
  memory_id UNINDEXED,
  project_id UNINDEXED,
  text,
  tokenize = 'porter unicode61'
);

-- Idempotent backfill for databases created before FTS5 was introduced.
INSERT INTO memory_fts (memory_id, project_id, text)
SELECT m.id, m.project_id, m.text
FROM memory m
WHERE NOT EXISTS (
  SELECT 1 FROM memory_fts f WHERE f.memory_id = m.id
);

-- Deduplicate any existing keyword pairs before enforcing uniqueness.
DELETE FROM memory_keyword
WHERE rowid NOT IN (
  SELECT MIN(rowid) FROM memory_keyword GROUP BY memory_id, keyword
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_memory_keyword_unique ON memory_keyword(memory_id, keyword);

-- Supporting indexes for orphan-source checks, supersede cleanup, and project history queries.
CREATE INDEX IF NOT EXISTS idx_memory_source ON memory(source_id);
CREATE INDEX IF NOT EXISTS idx_memory_supersedes ON memory(supersedes_id);
CREATE INDEX IF NOT EXISTS idx_source_project ON source(project_id);
CREATE INDEX IF NOT EXISTS idx_event_project_at ON memory_event(project_id, at);
