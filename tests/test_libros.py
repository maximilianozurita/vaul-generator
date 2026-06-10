"""Tests for core/libros.py — file-based book list CRUD."""

import pytest


@pytest.fixture(autouse=True)
def libros_file(tmp_path, monkeypatch):
	path = tmp_path / "Libros.md"
	import core.libros
	monkeypatch.setattr(core.libros._checklist, "_file", path)
	return path


class TestAddItem:
	def test_add_to_empty_list(self, libros_file):
		import core.libros
		core.libros.add_item("El nombre del viento")
		items = core.libros.get_pending()
		assert len(items) == 1
		assert items[0]["text"] == "El nombre del viento"

	def test_add_multiple_preserves_order(self, libros_file):
		import core.libros
		core.libros.add_item("Libro A")
		core.libros.add_item("Libro B")
		assert [i["text"] for i in core.libros.get_pending()] == ["Libro A", "Libro B"]

	def test_strips_whitespace(self, libros_file):
		import core.libros
		core.libros.add_item("  Dune  ")
		assert core.libros.get_pending()[0]["text"] == "Dune"

	def test_creates_file_when_missing(self, libros_file):
		import core.libros
		assert not libros_file.exists()
		core.libros.add_item("algo")
		assert libros_file.exists()

	def test_item_written_with_checkbox_format(self, libros_file):
		import core.libros
		core.libros.add_item("Dune")
		assert "- [ ] Dune" in libros_file.read_text()

	def test_created_file_has_required_sections(self, libros_file):
		import core.libros
		core.libros.add_item("x")
		content = libros_file.read_text()
		assert "## Por Leer" in content
		assert "## Leídos" in content

	def test_indexes_are_1_based(self, libros_file):
		import core.libros
		core.libros.add_item("A")
		core.libros.add_item("B")
		items = core.libros.get_pending()
		assert items[0]["index"] == 1
		assert items[1]["index"] == 2


class TestGetPending:
	def test_empty_returns_empty_list(self, libros_file):
		import core.libros
		assert core.libros.get_pending() == []

	def test_returns_all_pending(self, libros_file):
		import core.libros
		core.libros.add_item("A")
		core.libros.add_item("B")
		assert len(core.libros.get_pending()) == 2

	def test_each_item_has_index_and_text(self, libros_file):
		import core.libros
		core.libros.add_item("cosa")
		item = core.libros.get_pending()[0]
		assert "index" in item and "text" in item


class TestMarkDone:
	def test_removes_from_pending(self, libros_file):
		import core.libros
		core.libros.add_item("Libro A")
		core.libros.add_item("Libro B")
		assert core.libros.mark_done(1) is True
		remaining = core.libros.get_pending()
		assert len(remaining) == 1
		assert remaining[0]["text"] == "Libro B"

	def test_moves_to_leidos_section(self, libros_file):
		import core.libros
		core.libros.add_item("Dune")
		core.libros.mark_done(1)
		content = libros_file.read_text()
		assert "- [x] Dune" in content
		assert "- [ ] Dune" not in content

	def test_index_zero_returns_false(self, libros_file):
		import core.libros
		core.libros.add_item("item")
		assert core.libros.mark_done(0) is False

	def test_index_out_of_range_returns_false(self, libros_file):
		import core.libros
		core.libros.add_item("item")
		assert core.libros.mark_done(5) is False

	def test_empty_list_returns_false(self, libros_file):
		import core.libros
		assert core.libros.mark_done(1) is False

	def test_mark_last_item_done(self, libros_file):
		import core.libros
		core.libros.add_item("única")
		assert core.libros.mark_done(1) is True
		assert core.libros.get_pending() == []
