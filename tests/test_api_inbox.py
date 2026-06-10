"""Tests for /inbox and /notes API endpoints."""

from unittest.mock import patch


class TestCreateInbox:
	def test_valid_telegram_message(self, client):
		with patch("core.db.insert_inbox", return_value=42):
			resp = client.post("/inbox", json={
				"content": "hola mundo",
				"source": "telegram",
				"metadata": {"chat_id": 123},
			})
		assert resp.status_code == 200
		assert resp.json()["inbox_id"] == 42

	def test_valid_api_source(self, client):
		with patch("core.db.insert_inbox", return_value=1):
			resp = client.post("/inbox", json={"content": "texto", "source": "api"})
		assert resp.status_code == 200

	def test_invalid_source_rejected(self, client):
		resp = client.post("/inbox", json={"content": "texto", "source": "whatsapp"})
		assert resp.status_code == 422

	def test_invalid_source_cli_rejected(self, client):
		resp = client.post("/inbox", json={"content": "texto", "source": "cli"})
		assert resp.status_code == 422

	def test_default_source_is_telegram(self, client):
		with patch("core.db.insert_inbox", return_value=1) as mock_insert:
			client.post("/inbox", json={"content": "texto"})
		assert mock_insert.call_args[0][1] == "telegram"

	def test_metadata_passed_through(self, client):
		with patch("core.db.insert_inbox", return_value=1) as mock_insert:
			client.post("/inbox", json={
				"content": "texto",
				"source": "telegram",
				"metadata": {"chat_id": 999, "username": "user"},
			})
		assert mock_insert.call_args[0][2] == {"chat_id": 999, "username": "user"}


class TestGetUnprocessed:
	def test_returns_items_list(self, client):
		with patch("core.db.get_unprocessed_inbox", return_value=[]):
			resp = client.get("/inbox/unprocessed")
		assert resp.status_code == 200
		assert "items" in resp.json()

	def test_limit_param_passed_through(self, client):
		with patch("core.db.get_unprocessed_inbox", return_value=[]) as mock_get:
			client.get("/inbox/unprocessed?limit=5")
		mock_get.assert_called_once_with(5)


class TestMarkProcessed:
	def test_returns_ok(self, client):
		with patch("core.db.mark_processed"):
			resp = client.post("/inbox/1/mark-processed")
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_calls_db_with_correct_id(self, client):
		with patch("core.db.mark_processed") as mock_mark:
			client.post("/inbox/7/mark-processed")
		mock_mark.assert_called_once_with(7)


class TestMarkError:
	def test_returns_ok(self, client):
		with patch("core.db.mark_processed"):
			resp = client.post("/inbox/1/mark-error")
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_passes_error_detail(self, client):
		with patch("core.db.mark_processed") as mock_mark:
			client.post("/inbox/3/mark-error", params={"detail": "falla en classify"})
		call = mock_mark.call_args
		assert call[0][0] == 3                         # inbox_id positional
		assert call[1]["error"] == "falla en classify"  # error keyword


class TestNotesEmbedding:
	def test_pending_embedding_returns_items(self, client):
		with patch("core.db.get_notes_pending_embedding", return_value=[]):
			resp = client.get("/notes/pending-embedding")
		assert resp.status_code == 200

	def test_mark_embedded_returns_ok(self, client):
		with patch("core.db.mark_note_embedded"):
			resp = client.post("/notes/5/mark-embedded")
		assert resp.status_code == 200
		assert resp.json()["ok"] is True
