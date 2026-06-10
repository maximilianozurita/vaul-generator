"""Tests for core/db.py — SQLite data access layer."""

import pytest


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
	"""Redirect all DB operations to a fresh temp database."""
	import core.db
	db_path = tmp_path / "test.db"
	monkeypatch.setattr(core.db, "DB_PATH", db_path)
	core.db.init_db()
	return db_path


# ---------------------------------------------------------------------------
# inbox
# ---------------------------------------------------------------------------

class TestInboxInsert:
	def test_returns_positive_id(self):
		import core.db
		inbox_id = core.db.insert_inbox("hola", "telegram", {"chat_id": 123})
		assert inbox_id > 0

	def test_content_stored_correctly(self):
		import core.db
		core.db.insert_inbox("texto de prueba", "api", {})
		items = core.db.get_unprocessed_inbox()
		assert items[0]["content"] == "texto de prueba"

	def test_source_stored_correctly(self):
		import core.db
		core.db.insert_inbox("x", "api", {})
		items = core.db.get_unprocessed_inbox()
		assert items[0]["source"] == "api"

	def test_new_item_is_unprocessed(self):
		import core.db
		core.db.insert_inbox("x", "telegram", {})
		items = core.db.get_unprocessed_inbox()
		assert items[0]["processed"] == 0


class TestGetUnprocessed:
	def test_excludes_processed_items(self):
		import core.db
		id1 = core.db.insert_inbox("procesado", "telegram", {})
		core.db.insert_inbox("pendiente", "telegram", {})
		core.db.mark_processed(id1)
		items = core.db.get_unprocessed_inbox()
		assert len(items) == 1
		assert items[0]["content"] == "pendiente"

	def test_respects_limit(self):
		import core.db
		for i in range(5):
			core.db.insert_inbox(f"msg {i}", "telegram", {})
		assert len(core.db.get_unprocessed_inbox(limit=3)) == 3

	def test_returns_empty_when_all_processed(self):
		import core.db
		id1 = core.db.insert_inbox("x", "telegram", {})
		core.db.mark_processed(id1)
		assert core.db.get_unprocessed_inbox() == []


class TestMarkProcessed:
	def test_sets_processed_flag(self):
		import core.db
		inbox_id = core.db.insert_inbox("test", "telegram", {})
		core.db.mark_processed(inbox_id)
		assert core.db.get_unprocessed_inbox() == []

	def test_stores_error_message(self):
		import core.db
		inbox_id = core.db.insert_inbox("bad", "api", {})
		core.db.mark_processed(inbox_id, error="falla en classify")
		with core.db.get_conn() as conn:
			row = conn.execute(
				"SELECT processing_error FROM inbox WHERE id = ?", (inbox_id,)
			).fetchone()
		assert row["processing_error"] == "falla en classify"

	def test_no_error_stores_none(self):
		import core.db
		inbox_id = core.db.insert_inbox("ok", "api", {})
		core.db.mark_processed(inbox_id)
		with core.db.get_conn() as conn:
			row = conn.execute(
				"SELECT processing_error FROM inbox WHERE id = ?", (inbox_id,)
			).fetchone()
		assert row["processing_error"] is None


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------

class TestNoteInsert:
	def test_returns_positive_id(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		note_id = core.db.insert_note(inbox_id, "concepto", "Mi concepto", "/review/x.md", {})
		assert note_id > 0

	def test_get_by_inbox_id(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		core.db.insert_note(inbox_id, "concepto", "Mi concepto", "/review/x.md", {})
		note = core.db.get_note_by_inbox_id(inbox_id)
		assert note is not None
		assert note["nombre"] == "Mi concepto"

	def test_vault_path_initially_null(self):
		import core.db
		inbox_id = core.db.insert_inbox("x", "api", {})
		note_id = core.db.insert_note(inbox_id, "journal", "Diario", "/review/d.md", {})
		note = core.db.get_note_by_inbox_id(inbox_id)
		assert note["vault_path"] is None

	def test_all_tipos_accepted(self):
		import core.db
		for tipo in ("concepto", "journal", "proyecto", "investigacion"):
			inbox_id = core.db.insert_inbox(f"texto {tipo}", "api", {})
			note_id = core.db.insert_note(inbox_id, tipo, f"Nota {tipo}", "/review/x.md", {})
			assert note_id > 0


class TestNoteVaultPath:
	def test_set_vault_path(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		note_id = core.db.insert_note(inbox_id, "concepto", "X", "/review/x.md", {})
		core.db.set_note_vault_path(note_id, "Tech/IA/X.md")
		note = core.db.get_note_by_vault_path("Tech/IA/X.md")
		assert note is not None
		assert note["id"] == note_id

	def test_get_by_vault_path_not_found(self):
		import core.db
		assert core.db.get_note_by_vault_path("no/existe.md") is None


class TestNotesPendingEmbedding:
	def test_note_with_vault_path_and_no_chunks_is_pending(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		note_id = core.db.insert_note(inbox_id, "concepto", "X", "/review/x.md", {})
		core.db.set_note_vault_path(note_id, "X.md")
		ids = [n["id"] for n in core.db.get_notes_pending_embedding()]
		assert note_id in ids

	def test_note_without_vault_path_not_pending(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		note_id = core.db.insert_note(inbox_id, "concepto", "X", "/review/x.md", {})
		# vault_path is NULL → not pending
		ids = [n["id"] for n in core.db.get_notes_pending_embedding()]
		assert note_id not in ids

	def test_mark_embedded_removes_from_pending(self):
		import core.db
		inbox_id = core.db.insert_inbox("texto", "api", {})
		note_id = core.db.insert_note(inbox_id, "concepto", "X", "/review/x.md", {})
		core.db.set_note_vault_path(note_id, "X.md")
		core.db.mark_note_embedded(note_id)
		ids = [n["id"] for n in core.db.get_notes_pending_embedding()]
		assert note_id not in ids


# ---------------------------------------------------------------------------
# pending_actions
# ---------------------------------------------------------------------------

class TestPendingActions:
	def test_save_and_retrieve(self):
		import core.db
		import json
		with core.db.get_conn() as conn:
			conn.execute(
				"INSERT OR REPLACE INTO pending_actions (chat_id, action_type, payload_json) VALUES (?, ?, ?)",
				("123", "todos", json.dumps({"todos": [{"index": 1, "text": "A"}]})),
			)
		with core.db.get_conn() as conn:
			row = conn.execute(
				"SELECT * FROM pending_actions WHERE chat_id = ?", ("123",)
			).fetchone()
		assert row is not None
		assert row["action_type"] == "todos"

	def test_delete_clears_action(self):
		import core.db
		import json
		with core.db.get_conn() as conn:
			conn.execute(
				"INSERT OR REPLACE INTO pending_actions (chat_id, action_type, payload_json) VALUES (?, ?, ?)",
				("456", "add_task", json.dumps({})),
			)
		with core.db.get_conn() as conn:
			conn.execute("DELETE FROM pending_actions WHERE chat_id = ?", ("456",))
		with core.db.get_conn() as conn:
			row = conn.execute(
				"SELECT * FROM pending_actions WHERE chat_id = ?", ("456",)
			).fetchone()
		assert row is None

	def test_insert_replace_upserts(self):
		import core.db
		import json
		for action_type in ("todos", "add_task"):
			with core.db.get_conn() as conn:
				conn.execute(
					"INSERT OR REPLACE INTO pending_actions (chat_id, action_type, payload_json) VALUES (?, ?, ?)",
					("789", action_type, json.dumps({})),
				)
		with core.db.get_conn() as conn:
			row = conn.execute(
				"SELECT action_type FROM pending_actions WHERE chat_id = ?", ("789",)
			).fetchone()
		assert row["action_type"] == "add_task"  # last write wins
