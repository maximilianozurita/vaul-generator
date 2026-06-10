"""Tests for core/todo.py — file-based todo CRUD."""

import pytest


@pytest.fixture(autouse=True)
def todo_file(tmp_path, monkeypatch):
	path = tmp_path / "ToDo.md"
	import core.todo
	monkeypatch.setattr(core.todo._checklist, "_file", path)
	return path


class TestInitFile:
	def test_creates_file_with_sections(self, todo_file):
		import core.todo
		core.todo.get_pending()  # triggers _init_file internally
		content = todo_file.read_text()
		assert "## Pendientes" in content
		assert "## Completados" in content

	def test_idempotent_when_file_exists(self, todo_file):
		import core.todo
		todo_file.write_text("contenido existente", encoding="utf-8")
		core.todo.get_pending()  # should not overwrite
		assert todo_file.read_text() == "contenido existente"


class TestParsePending:
	def test_empty_section(self, todo_file):
		import core.todo
		todo_file.write_text("## Pendientes\n\n## Completados\n", encoding="utf-8")
		assert core.todo.get_pending() == []

	def test_single_item(self, todo_file):
		import core.todo
		todo_file.write_text("## Pendientes\n- [ ] Aprender Rust\n## Completados\n", encoding="utf-8")
		assert core.todo.get_pending()[0]["text"] == "Aprender Rust"

	def test_multiple_items_in_order(self, todo_file):
		import core.todo
		todo_file.write_text("## Pendientes\n- [ ] Tarea 1\n- [ ] Tarea 2\n## Completados\n", encoding="utf-8")
		assert [i["text"] for i in core.todo.get_pending()] == ["Tarea 1", "Tarea 2"]

	def test_done_items_not_included(self, todo_file):
		import core.todo
		todo_file.write_text("## Pendientes\n- [ ] Pendiente\n- [x] Hecho\n## Completados\n", encoding="utf-8")
		assert [i["text"] for i in core.todo.get_pending()] == ["Pendiente"]

	def test_stops_at_next_heading(self, todo_file):
		import core.todo
		todo_file.write_text("## Pendientes\n- [ ] Item\n## Completados\n- [ ] No incluir\n", encoding="utf-8")
		assert [i["text"] for i in core.todo.get_pending()] == ["Item"]

	def test_no_section_returns_empty(self, todo_file):
		import core.todo
		todo_file.write_text("sin sección pendientes", encoding="utf-8")
		assert core.todo.get_pending() == []


class TestAddItem:
	def test_add_to_empty_list(self, todo_file):
		import core.todo
		core.todo.add_item("Aprender Rust")
		items = core.todo.get_pending()
		assert len(items) == 1
		assert items[0]["text"] == "Aprender Rust"

	def test_add_strips_whitespace(self, todo_file):
		import core.todo
		core.todo.add_item("  texto con espacios  ")
		assert core.todo.get_pending()[0]["text"] == "texto con espacios"

	def test_add_multiple_preserves_order(self, todo_file):
		import core.todo
		core.todo.add_item("Primero")
		core.todo.add_item("Segundo")
		core.todo.add_item("Tercero")
		texts = [i["text"] for i in core.todo.get_pending()]
		assert texts == ["Primero", "Segundo", "Tercero"]

	def test_creates_file_when_missing(self, todo_file):
		import core.todo
		assert not todo_file.exists()
		core.todo.add_item("algo")
		assert todo_file.exists()

	def test_item_written_with_checkbox_format(self, todo_file):
		import core.todo
		core.todo.add_item("mi tarea")
		assert "- [ ] mi tarea" in todo_file.read_text()

	def test_indexes_are_1_based(self, todo_file):
		import core.todo
		core.todo.add_item("A")
		core.todo.add_item("B")
		items = core.todo.get_pending()
		assert items[0]["index"] == 1
		assert items[1]["index"] == 2


class TestGetPending:
	def test_returns_empty_on_fresh_file(self, todo_file):
		import core.todo
		assert core.todo.get_pending() == []

	def test_returns_all_pending_items(self, todo_file):
		import core.todo
		core.todo.add_item("A")
		core.todo.add_item("B")
		assert len(core.todo.get_pending()) == 2

	def test_each_item_has_index_and_text(self, todo_file):
		import core.todo
		core.todo.add_item("cosa")
		item = core.todo.get_pending()[0]
		assert "index" in item
		assert "text" in item


class TestMarkDone:
	def test_removes_item_from_pending(self, todo_file):
		import core.todo
		core.todo.add_item("Tarea 1")
		core.todo.add_item("Tarea 2")
		result = core.todo.mark_done(1)
		assert result is True
		remaining = core.todo.get_pending()
		assert len(remaining) == 1
		assert remaining[0]["text"] == "Tarea 2"

	def test_moves_item_to_completados(self, todo_file):
		import core.todo
		core.todo.add_item("Completar esto")
		core.todo.mark_done(1)
		content = todo_file.read_text()
		assert "- [x] Completar esto" in content
		assert "- [ ] Completar esto" not in content

	def test_index_zero_returns_false(self, todo_file):
		import core.todo
		core.todo.add_item("item")
		assert core.todo.mark_done(0) is False

	def test_index_out_of_range_returns_false(self, todo_file):
		import core.todo
		core.todo.add_item("item")
		assert core.todo.mark_done(2) is False

	def test_empty_list_returns_false(self, todo_file):
		import core.todo
		assert core.todo.mark_done(1) is False

	def test_remaining_items_reindex_correctly(self, todo_file):
		import core.todo
		core.todo.add_item("A")
		core.todo.add_item("B")
		core.todo.add_item("C")
		core.todo.mark_done(2)  # removes B
		remaining = core.todo.get_pending()
		assert [i["text"] for i in remaining] == ["A", "C"]
		assert remaining[0]["index"] == 1
		assert remaining[1]["index"] == 2

	def test_mark_last_item_done(self, todo_file):
		import core.todo
		core.todo.add_item("única")
		assert core.todo.mark_done(1) is True
		assert core.todo.get_pending() == []
