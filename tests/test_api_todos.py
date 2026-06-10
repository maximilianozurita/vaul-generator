"""Tests for /todo API endpoints."""

from unittest.mock import patch


class TestAddTodo:
	def test_add_valid_todo(self, client):
		with patch("core.todo.add_item") as mock_add:
			resp = client.post("/todo", json={"text": "Aprender Rust"})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True
		mock_add.assert_called_once_with("Aprender Rust")

	def test_empty_text_rejected(self, client):
		resp = client.post("/todo", json={"text": ""})
		assert resp.status_code == 422

	def test_whitespace_only_rejected(self, client):
		with patch("core.todo.add_item"):
			resp = client.post("/todo", json={"text": "   "})
		assert resp.status_code == 422

	def test_response_message(self, client):
		with patch("core.todo.add_item"):
			resp = client.post("/todo", json={"text": "algo"})
		assert "✓" in resp.json()["message"]


class TestListTodos:
	def test_empty_list(self, client):
		with patch("core.todo.get_pending", return_value=[]):
			resp = client.get("/todo")
		assert resp.status_code == 200
		data = resp.json()
		assert data["todos"] == []
		assert data["total"] == 0

	def test_returns_items_with_index_and_text(self, client):
		with patch("core.todo.get_pending", return_value=[
			{"index": 1, "text": "Tarea A"},
			{"index": 2, "text": "Tarea B"},
		]):
			resp = client.get("/todo")
		assert resp.status_code == 200
		data = resp.json()
		assert data["total"] == 2
		assert data["todos"][0]["text"] == "Tarea A"
		assert data["todos"][1]["index"] == 2

	def test_total_matches_list_length(self, client):
		items = [{"index": i + 1, "text": f"item {i}"} for i in range(3)]
		with patch("core.todo.get_pending", return_value=items):
			resp = client.get("/todo")
		assert resp.json()["total"] == 3


class TestMarkDone:
	def test_valid_index_returns_ok(self, client):
		with patch("core.todo.mark_done", return_value=True):
			resp = client.post("/todo/done", json={"index": 1})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_not_found_index_returns_404(self, client):
		with patch("core.todo.mark_done", return_value=False):
			resp = client.post("/todo/done", json={"index": 99})
		assert resp.status_code == 404

	def test_missing_index_field_rejected(self, client):
		resp = client.post("/todo/done", json={})
		assert resp.status_code == 422
