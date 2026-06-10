"""Tests for /media API endpoints."""

from unittest.mock import patch


class TestAddMedia:
	def test_add_valid_item(self, client):
		with patch("core.media.add_item") as mock_add:
			resp = client.post("/media", json={"text": "Breaking Bad"})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True
		mock_add.assert_called_once_with("Breaking Bad")

	def test_empty_text_rejected(self, client):
		resp = client.post("/media", json={"text": ""})
		assert resp.status_code == 422

	def test_whitespace_only_rejected(self, client):
		with patch("core.media.add_item"):
			resp = client.post("/media", json={"text": "   "})
		assert resp.status_code == 422


class TestListMedia:
	def test_empty_list(self, client):
		with patch("core.media.get_pending", return_value=[]):
			resp = client.get("/media")
		assert resp.status_code == 200
		data = resp.json()
		assert data["items"] == []
		assert data["total"] == 0

	def test_returns_items(self, client):
		with patch("core.media.get_pending", return_value=[
			{"index": 1, "text": "Inception"},
			{"index": 2, "text": "Interstellar"},
		]):
			resp = client.get("/media")
		data = resp.json()
		assert data["total"] == 2
		assert data["items"][0]["text"] == "Inception"


class TestMarkMediaDone:
	def test_valid_index_returns_ok(self, client):
		with patch("core.media.mark_done", return_value=True):
			resp = client.post("/media/done", json={"index": 1})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_not_found_returns_404(self, client):
		with patch("core.media.mark_done", return_value=False):
			resp = client.post("/media/done", json={"index": 99})
		assert resp.status_code == 404

	def test_missing_index_rejected(self, client):
		resp = client.post("/media/done", json={})
		assert resp.status_code == 422
