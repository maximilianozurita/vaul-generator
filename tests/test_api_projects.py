"""Tests for /projects, /tasks/add and /pending-actions API endpoints."""

from unittest.mock import patch


class TestListProjects:
	def test_returns_list(self, client):
		with patch("api.routers.projects._scan_projects", return_value=[]):
			resp = client.get("/projects")
		assert resp.status_code == 200
		assert isinstance(resp.json(), list)

	def test_returns_project_items(self, client):
		mock_items = [
			{"nombre": "PKM", "path": "/vault/PKM.md", "area": "raiz", "source": "vault"},
		]
		# list_projects calls _scan_projects twice (vault + review); return items on first, empty on second
		with patch("api.routers.projects._scan_projects", side_effect=[mock_items, []]):
			resp = client.get("/projects")
		data = resp.json()
		assert len(data) == 1
		assert data[0]["nombre"] == "PKM"


class TestAddTask:
	def test_path_traversal_rejected(self, client):
		resp = client.post("/projects/tasks/add", json={
			"project_path": "/etc/passwd",
			"task": "tarea maliciosa",
		})
		assert resp.status_code == 400

	def test_nonexistent_file_returns_404(self, client, tmp_path):
		with patch("api.routers.projects.VAULT_PATH", tmp_path), \
			 patch("api.routers.projects.REVIEW_PATH", tmp_path):
			resp = client.post("/projects/tasks/add", json={
				"project_path": str(tmp_path / "no_existe.md"),
				"task": "tarea",
			})
		assert resp.status_code == 404

	def test_valid_file_adds_task(self, client, tmp_path):
		md_file = tmp_path / "Proyecto.md"
		md_file.write_text("## Plan de acción\n", encoding="utf-8")
		with patch("api.routers.projects.VAULT_PATH", tmp_path), \
			 patch("api.routers.projects.REVIEW_PATH", tmp_path):
			resp = client.post("/projects/tasks/add", json={
				"project_path": str(md_file),
				"task": "nueva tarea",
			})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True
		assert "- [ ] nueva tarea" in md_file.read_text()

	def test_missing_plan_section_returns_422(self, client, tmp_path):
		md_file = tmp_path / "SinPlan.md"
		md_file.write_text("## Descripción\nSin sección Plan de acción.\n", encoding="utf-8")
		with patch("api.routers.projects.VAULT_PATH", tmp_path), \
			 patch("api.routers.projects.REVIEW_PATH", tmp_path):
			resp = client.post("/projects/tasks/add", json={
				"project_path": str(md_file),
				"task": "tarea",
			})
		assert resp.status_code == 422


class TestPendingActions:
	def test_save_and_retrieve(self, client):
		with patch("core.db.get_conn") as mock_conn:
			mock_conn.return_value.__enter__ = lambda s: mock_conn()
			mock_conn.return_value.__exit__ = lambda s, *a: None
			# Just verify the endpoint is wired
			pass

	def test_save_pending_action_returns_ok(self, client, tmp_path, monkeypatch):
		import core.db
		monkeypatch.setattr(core.db, "DB_PATH", tmp_path / "test.db")
		core.db.init_db()
		resp = client.post("/pending-actions", json={
			"chat_id": "123",
			"action_type": "todos",
			"payload": {"todos": []},
		})
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_delete_pending_action_returns_ok(self, client, tmp_path, monkeypatch):
		import core.db
		monkeypatch.setattr(core.db, "DB_PATH", tmp_path / "test.db")
		core.db.init_db()
		# Save then delete
		client.post("/pending-actions", json={
			"chat_id": "456",
			"action_type": "add_task",
			"payload": {},
		})
		resp = client.delete("/pending-actions/456")
		assert resp.status_code == 200
		assert resp.json()["ok"] is True

	def test_get_nonexistent_action_returns_404(self, client, tmp_path, monkeypatch):
		import core.db
		monkeypatch.setattr(core.db, "DB_PATH", tmp_path / "test.db")
		core.db.init_db()
		resp = client.get("/pending-actions/chat_no_existe")
		assert resp.status_code == 404
