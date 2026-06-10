"""Tests for API input validation — path traversal, field bounds."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


@pytest.fixture
def client():
	with patch("core.embeddings.get_embeddings"), \
		 patch("core.db.init_db"), \
		 patch("core.config.Settings.validate_runtime"):
		from api.server import app
		# raise_server_exceptions=False lets startup errors be ignored in tests
		return TestClient(app, raise_server_exceptions=False)


class TestGenerateChunksValidation:
	def test_path_traversal_rejected(self, client):
		resp = client.post("/generate-chunks/", json={
			"vault_file": "../../etc/passwd",
			"note_id": 0,
		})
		assert resp.status_code == 400

	def test_nonexistent_file_returns_404(self, client):
		resp = client.post("/generate-chunks/", json={
			"vault_file": "no_existe.md",
			"note_id": 0,
		})
		assert resp.status_code == 404


class TestSearchValidation:
	def test_empty_query_rejected(self, client):
		resp = client.post("/search/", json={"query": ""})
		assert resp.status_code == 422

	def test_top_k_zero_rejected(self, client):
		resp = client.post("/search/", json={"query": "test", "top_k": 0})
		assert resp.status_code == 422

	def test_top_k_over_100_rejected(self, client):
		resp = client.post("/search/", json={"query": "test", "top_k": 101})
		assert resp.status_code == 422

	def test_invalid_filter_tipo_rejected(self, client):
		resp = client.post("/search/", json={"query": "test", "filter_tipo": "invalid_tipo"})
		assert resp.status_code == 422

	def test_valid_filter_tipo_accepted(self, client):
		with patch("core.rag.RAGService.search", return_value=[]):
			resp = client.post("/search/", json={"query": "test", "filter_tipo": "concepto"})
			assert resp.status_code == 200


class TestQueryValidation:
	def test_empty_query_rejected(self, client):
		resp = client.post("/query/", json={"query": ""})
		assert resp.status_code == 422

	def test_top_k_bounds_enforced(self, client):
		resp = client.post("/query/", json={"query": "test", "top_k": 200})
		assert resp.status_code == 422


class TestProjectsValidation:
	def test_path_traversal_in_add_task_rejected(self, client):
		resp = client.post("/projects/tasks/add", json={
			"project_path": "/etc/passwd",
			"task": "tarea maliciosa",
		})
		assert resp.status_code == 400
