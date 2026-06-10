-- PKM vault-generator — SQLite schema
-- Run: sqlite3 data/inbox.db < data/schema.sql
--
-- Migration for existing DBs (adds 'investigacion' to tipo CHECK):
-- Run once: python -c "from core.db import migrate_tipo_check; migrate_tipo_check()"

CREATE TABLE IF NOT EXISTS inbox (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    content          TEXT NOT NULL,
    source           TEXT NOT NULL CHECK(source IN ('cli', 'whatsapp', 'api', 'telegram')),
    timestamp        DATETIME NOT NULL DEFAULT (datetime('now', 'localtime')),
    processed        INTEGER NOT NULL DEFAULT 0 CHECK(processed IN (0, 1)),
    processing_error TEXT,
    metadata_json    TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_inbox_processed ON inbox(processed);
CREATE INDEX IF NOT EXISTS idx_inbox_timestamp ON inbox(timestamp);

CREATE TABLE IF NOT EXISTS notes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    inbox_id      INTEGER NOT NULL REFERENCES inbox(id),
    tipo          TEXT NOT NULL CHECK(tipo IN ('concepto', 'journal', 'proyecto', 'investigacion')),
    nombre        TEXT NOT NULL,
    review_path   TEXT NOT NULL,
    vault_path    TEXT,
    created_at    DATETIME NOT NULL DEFAULT (datetime('now', 'localtime')),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    embedded_at   DATETIME
);
CREATE INDEX IF NOT EXISTS idx_notes_inbox_id ON notes(inbox_id);
CREATE INDEX IF NOT EXISTS idx_notes_vault_path ON notes(vault_path);

CREATE TABLE IF NOT EXISTS chunks (
    id            TEXT PRIMARY KEY,
    note_id       INTEGER NOT NULL REFERENCES notes(id),
    vault_file    TEXT NOT NULL,
    tipo          TEXT NOT NULL CHECK(tipo IN ('concepto', 'journal', 'proyecto', 'investigacion')),
    concepto      TEXT NOT NULL,
    seccion       TEXT NOT NULL,
    texto         TEXT NOT NULL,
    relaciones    TEXT NOT NULL DEFAULT '[]',
    tags          TEXT NOT NULL DEFAULT '[]',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    embedded_at   DATETIME
);
CREATE INDEX IF NOT EXISTS idx_chunks_note_id ON chunks(note_id);
CREATE INDEX IF NOT EXISTS idx_chunks_vault_file ON chunks(vault_file);
CREATE INDEX IF NOT EXISTS idx_chunks_embedded ON chunks(embedded_at);

CREATE TABLE IF NOT EXISTS pending_actions (
    chat_id      TEXT PRIMARY KEY,
    action_type  TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at   DATETIME NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS processing_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    inbox_id    INTEGER REFERENCES inbox(id),
    stage       TEXT NOT NULL CHECK(stage IN ('classify', 'generate_md', 'chunk', 'embed')),
    status      TEXT NOT NULL CHECK(status IN ('ok', 'error')),
    message     TEXT,
    duration_ms INTEGER,
    created_at  DATETIME NOT NULL DEFAULT (datetime('now', 'localtime'))
);
