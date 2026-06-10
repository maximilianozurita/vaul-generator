"""
core/db.py — SQLite data access layer.

All database interactions go through this module.
Every other component imports from here; nothing else touches sqlite3 directly.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Generator


def _json_dumps(obj: object) -> str:
	"""JSON serializer that handles date/datetime objects."""
	def default(o: object) -> str:
		if isinstance(o, (date, datetime)):
			return o.isoformat()
		raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")
	return json.dumps(obj, ensure_ascii=False, default=default)

DB_PATH = Path(__file__).parent.parent / "data" / "inbox.db"
SCHEMA_PATH = Path(__file__).parent.parent / "data" / "schema.sql"


@contextmanager
def get_conn() -> Generator[sqlite3.Connection, None, None]:
	"""Yield a sqlite3 connection with WAL mode and Row factory enabled."""
	DB_PATH.parent.mkdir(parents=True, exist_ok=True)
	conn = sqlite3.connect(str(DB_PATH))
	conn.row_factory = sqlite3.Row
	conn.execute("PRAGMA journal_mode=WAL")
	conn.execute("PRAGMA foreign_keys=ON")
	try:
		yield conn
		conn.commit()
	except Exception:
		conn.rollback()
		raise
	finally:
		conn.close()


def init_db() -> None:
	"""Create all tables if they don't exist. Idempotent."""
	schema = SCHEMA_PATH.read_text()
	with get_conn() as conn:
		conn.executescript(schema)


def migrate_notes_embedded_at() -> None:
	"""
	Add embedded_at column to notes table for existing databases.
	Run once: python -c "from core.db import migrate_notes_embedded_at; migrate_notes_embedded_at()"
	"""
	with get_conn() as conn:
		cols = {row[1] for row in conn.execute("PRAGMA table_info(notes)").fetchall()}
		if "embedded_at" in cols:
			print("notes.embedded_at already exists — nothing to do.")
			return
		conn.execute("ALTER TABLE notes ADD COLUMN embedded_at DATETIME")
	print("Migration complete: embedded_at added to notes.")


def migrate_tipo_check() -> None:
	"""
	Add 'investigacion' to the tipo CHECK on notes and chunks tables.

	SQLite doesn't support ALTER TABLE to change constraints, so this
	recreates both tables preserving all existing data.
	Run once on existing databases after updating schema.sql.
	"""
	migrate_sql = """
	PRAGMA foreign_keys=OFF;

	CREATE TABLE IF NOT EXISTS notes_new (
		id            INTEGER PRIMARY KEY AUTOINCREMENT,
		inbox_id      INTEGER NOT NULL REFERENCES inbox(id),
		tipo          TEXT NOT NULL CHECK(tipo IN ('concepto', 'journal', 'proyecto', 'investigacion')),
		nombre        TEXT NOT NULL,
		review_path   TEXT NOT NULL,
		vault_path    TEXT,
		created_at    DATETIME NOT NULL DEFAULT (datetime('now', 'localtime')),
		metadata_json TEXT NOT NULL DEFAULT '{}'
	);
	INSERT INTO notes_new SELECT * FROM notes;
	DROP TABLE notes;
	ALTER TABLE notes_new RENAME TO notes;
	CREATE INDEX IF NOT EXISTS idx_notes_inbox_id ON notes(inbox_id);
	CREATE INDEX IF NOT EXISTS idx_notes_vault_path ON notes(vault_path);

	CREATE TABLE IF NOT EXISTS chunks_new (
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
	INSERT INTO chunks_new SELECT * FROM chunks;
	DROP TABLE chunks;
	ALTER TABLE chunks_new RENAME TO chunks;
	CREATE INDEX IF NOT EXISTS idx_chunks_note_id ON chunks(note_id);
	CREATE INDEX IF NOT EXISTS idx_chunks_vault_file ON chunks(vault_file);
	CREATE INDEX IF NOT EXISTS idx_chunks_embedded ON chunks(embedded_at);

	PRAGMA foreign_keys=ON;
	"""
	with get_conn() as conn:
		conn.executescript(migrate_sql)
	print("Migration complete: 'investigacion' added to tipo CHECK on notes and chunks.")


# ---------------------------------------------------------------------------
# inbox
# ---------------------------------------------------------------------------

def insert_inbox(content: str, source: str, metadata: dict) -> int:
	"""Insert a raw message into inbox. Returns the new row id."""
	with get_conn() as conn:
		cur = conn.execute(
			"INSERT INTO inbox (content, source, metadata_json) VALUES (?, ?, ?)",
			(content, source, json.dumps(metadata, ensure_ascii=False)),
		)
		return cur.lastrowid


def get_unprocessed_inbox(limit: int = 20) -> list[dict]:
	"""Return up to `limit` unprocessed inbox rows as dicts."""
	with get_conn() as conn:
		rows = conn.execute(
			"SELECT * FROM inbox WHERE processed = 0 ORDER BY timestamp LIMIT ?",
			(limit,),
		).fetchall()
		return [dict(row) for row in rows]


def mark_processed(inbox_id: int, error: str | None = None) -> None:
	"""Set processed=1 on an inbox row. Stores error message if provided."""
	with get_conn() as conn:
		conn.execute(
			"UPDATE inbox SET processed = 1, processing_error = ? WHERE id = ?",
			(error, inbox_id),
		)


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------

def insert_note(
	inbox_id: int,
	tipo: str,
	nombre: str,
	review_path: str,
	metadata: dict,
) -> int:
	"""Insert a generated note record. Returns new note id."""
	with get_conn() as conn:
		cur = conn.execute(
			"""INSERT INTO notes (inbox_id, tipo, nombre, review_path, metadata_json)
			   VALUES (?, ?, ?, ?, ?)""",
			(inbox_id, tipo, nombre, review_path, json.dumps(metadata, ensure_ascii=False)),
		)
		return cur.lastrowid


def set_note_vault_path(note_id: int, vault_path: str) -> None:
	"""Update the vault_path of a note after human approval."""
	with get_conn() as conn:
		conn.execute(
			"UPDATE notes SET vault_path = ? WHERE id = ?",
			(vault_path, note_id),
		)


def get_notes_pending_embedding() -> list[dict]:
	"""Return notes that have been approved (vault_path set) but not yet embedded."""
	with get_conn() as conn:
		rows = conn.execute(
			"""SELECT n.id, n.vault_path
			   FROM notes n
			   WHERE n.vault_path IS NOT NULL
				 AND n.embedded_at IS NULL
				 AND NOT EXISTS (
					 SELECT 1 FROM chunks c WHERE c.note_id = n.id
				 )""",
		).fetchall()
		return [dict(row) for row in rows]


def mark_note_embedded(note_id: int) -> None:
	"""Mark a note as embedded (sets embedded_at). Called after chunking+embedding, even if 0 chunks."""
	with get_conn() as conn:
		conn.execute(
			"UPDATE notes SET embedded_at = datetime('now', 'localtime') WHERE id = ?",
			(note_id,),
		)


def get_note_by_inbox_id(inbox_id: int) -> dict | None:
	with get_conn() as conn:
		row = conn.execute(
			"SELECT * FROM notes WHERE inbox_id = ? ORDER BY id DESC LIMIT 1",
			(inbox_id,),
		).fetchone()
		return dict(row) if row else None


def get_note_by_vault_path(vault_path: str) -> dict | None:
	"""Return the most recent notes row for a given vault_path, or None."""
	with get_conn() as conn:
		row = conn.execute(
			"SELECT * FROM notes WHERE vault_path = ? ORDER BY id DESC LIMIT 1",
			(vault_path,),
		).fetchone()
		return dict(row) if row else None


def nullify_note_vault_path(vault_path: str) -> None:
	"""Clear vault_path on a note when its file is deleted from the vault."""
	with get_conn() as conn:
		conn.execute(
			"UPDATE notes SET vault_path = NULL WHERE vault_path = ?",
			(vault_path,),
		)


def create_sync_inbox_entry() -> int:
	"""
	Insert a synthetic inbox row to anchor vault-sync notes.
	Returns the new row id.
	"""
	with get_conn() as conn:
		cur = conn.execute(
			"INSERT INTO inbox (content, source, processed, metadata_json) VALUES (?, ?, 1, ?)",
			(
				f"[vault-sync] {datetime.now().isoformat(timespec='seconds')}",
				"api",
				json.dumps({"vault_sync": True}),
			),
		)
		return cur.lastrowid


def create_sync_note(inbox_id: int, tipo: str, nombre: str, vault_path: str) -> int:
	"""
	Insert a synthetic notes row for a file written directly in the vault
	(i.e. not generated by the pipeline). Returns the new note id.

	'tipo' is mapped to the schema CHECK set; 'investigacion' → 'concepto'.
	"""
	schema_tipo = tipo if tipo in ("concepto", "journal", "proyecto") else "concepto"
	with get_conn() as conn:
		cur = conn.execute(
			"""INSERT INTO notes (inbox_id, tipo, nombre, review_path, vault_path, metadata_json)
			   VALUES (?, ?, ?, ?, ?, ?)""",
			(
				inbox_id,
				schema_tipo,
				nombre,
				vault_path,   # no review stage for direct-vault files
				vault_path,
				json.dumps({"vault_sync_direct": True, "tipo_inferred": tipo}),
			),
		)
		return cur.lastrowid


# ---------------------------------------------------------------------------
# chunks
# ---------------------------------------------------------------------------

def insert_chunk(chunk: dict) -> None:
	"""Insert a chunk row. chunk must match the chunk JSON schema."""
	with get_conn() as conn:
		conn.execute(
			"""INSERT OR REPLACE INTO chunks
			   (id, note_id, vault_file, tipo, concepto, seccion, texto,
				relaciones, tags, metadata_json)
			   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
			(
				chunk["id"],
				chunk["note_id"],
				chunk["fuente"],
				chunk["tipo"],
				chunk["concepto"],
				chunk["seccion"],
				chunk["texto"],
				_json_dumps(chunk.get("relaciones", [])),
				_json_dumps(chunk.get("tags", [])),
				_json_dumps(chunk.get("metadata", {})),
			),
		)


def mark_chunk_embedded(chunk_id: str) -> None:
	"""Set embedded_at = now() for a chunk."""
	with get_conn() as conn:
		conn.execute(
			"UPDATE chunks SET embedded_at = datetime('now', 'localtime') WHERE id = ?",
			(chunk_id,),
		)


def delete_chunks_by_file(vault_file: str) -> int:
	"""Delete all chunks for a vault file. Returns count deleted."""
	with get_conn() as conn:
		cur = conn.execute(
			"DELETE FROM chunks WHERE vault_file = ?",
			(vault_file,),
		)
		return cur.rowcount


def get_chunks_by_file(vault_file: str) -> list[dict]:
	"""Return all chunks for a given vault file."""
	with get_conn() as conn:
		rows = conn.execute(
			"SELECT * FROM chunks WHERE vault_file = ?",
			(vault_file,),
		).fetchall()
		return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# processing_log
# ---------------------------------------------------------------------------

def log_processing(
	inbox_id: int | None,
	stage: str,
	status: str,
	message: str = "",
	duration_ms: int = 0,
) -> None:
	"""Append a row to processing_log for observability."""
	with get_conn() as conn:
		conn.execute(
			"""INSERT INTO processing_log (inbox_id, stage, status, message, duration_ms)
			   VALUES (?, ?, ?, ?, ?)""",
			(inbox_id, stage, status, message, duration_ms),
		)
