"""Tests for core/markdown_list.py — MarkdownChecklist shared base class."""

import pytest
from pathlib import Path

from core.markdown_list import MarkdownChecklist


_HEADER = """\
---
tipo: test
updated: {updated}
---

# Lista de prueba

## Pendientes

## Hechos
"""


@pytest.fixture
def checklist(tmp_path) -> MarkdownChecklist:
	return MarkdownChecklist(
		file_path=tmp_path / "lista.md",
		header_template=_HEADER,
		pending_section="Pendientes",
		done_section="Hechos",
	)


# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------

class TestInitFile:
	def test_creates_file_on_first_read(self, checklist):
		assert not checklist._file.exists()
		checklist.get_pending()
		assert checklist._file.exists()

	def test_created_file_has_both_sections(self, checklist):
		checklist.get_pending()
		content = checklist._file.read_text()
		assert "## Pendientes" in content
		assert "## Hechos" in content

	def test_does_not_overwrite_existing_file(self, checklist):
		checklist._file.write_text("contenido existente", encoding="utf-8")
		checklist.get_pending()
		assert checklist._file.read_text() == "contenido existente"


# ---------------------------------------------------------------------------
# ParsePending
# ---------------------------------------------------------------------------

class TestParsePending:
	def test_empty_section_returns_empty_list(self, checklist):
		checklist._file.write_text("## Pendientes\n\n## Hechos\n", encoding="utf-8")
		assert checklist.get_pending() == []

	def test_returns_item_texts(self, checklist):
		checklist._file.write_text("## Pendientes\n- [ ] Tarea A\n## Hechos\n", encoding="utf-8")
		assert checklist.get_pending()[0]["text"] == "Tarea A"

	def test_multiple_items_in_order(self, checklist):
		checklist._file.write_text(
			"## Pendientes\n- [ ] A\n- [ ] B\n- [ ] C\n## Hechos\n", encoding="utf-8"
		)
		texts = [i["text"] for i in checklist.get_pending()]
		assert texts == ["A", "B", "C"]

	def test_done_items_excluded(self, checklist):
		checklist._file.write_text(
			"## Pendientes\n- [ ] pendiente\n- [x] hecho\n## Hechos\n", encoding="utf-8"
		)
		assert [i["text"] for i in checklist.get_pending()] == ["pendiente"]

	def test_stops_at_next_heading(self, checklist):
		checklist._file.write_text(
			"## Pendientes\n- [ ] A\n## Hechos\n- [ ] no incluir\n", encoding="utf-8"
		)
		assert len(checklist.get_pending()) == 1

	def test_items_are_1_based_indexed(self, checklist):
		checklist._file.write_text("## Pendientes\n- [ ] A\n- [ ] B\n## Hechos\n", encoding="utf-8")
		items = checklist.get_pending()
		assert items[0]["index"] == 1
		assert items[1]["index"] == 2


# ---------------------------------------------------------------------------
# FindInsertPosition
# ---------------------------------------------------------------------------

class TestFindInsertPosition:
	def test_raises_on_missing_section(self, checklist):
		checklist._file.write_text("sin sección", encoding="utf-8")
		lines = checklist._file.read_text().splitlines()
		with pytest.raises(ValueError, match="missing"):
			checklist._find_insert_position(lines, "Pendientes")

	def test_inserts_after_heading_when_empty(self, checklist):
		content = "## Pendientes\n\n## Hechos\n"
		lines = content.splitlines()
		pos = checklist._find_insert_position(lines, "Pendientes")
		# Should be after the "## Pendientes" line (index 0) → 1 or 2
		assert pos >= 1

	def test_inserts_after_last_item(self, checklist):
		content = "## Pendientes\n- [ ] A\n- [ ] B\n## Hechos\n"
		lines = content.splitlines()
		pos = checklist._find_insert_position(lines, "Pendientes")
		# Should be after "- [ ] B" (index 2), so pos = 3
		assert lines[pos - 1].startswith("- ")


# ---------------------------------------------------------------------------
# AddItem
# ---------------------------------------------------------------------------

class TestAddItem:
	def test_creates_file_when_missing(self, checklist):
		assert not checklist._file.exists()
		checklist.add_item("nueva tarea")
		assert checklist._file.exists()

	def test_item_appears_in_pending(self, checklist):
		checklist.add_item("hacer algo")
		items = checklist.get_pending()
		assert len(items) == 1
		assert items[0]["text"] == "hacer algo"

	def test_strips_whitespace(self, checklist):
		checklist.add_item("  con espacios  ")
		assert checklist.get_pending()[0]["text"] == "con espacios"

	def test_multiple_items_preserve_order(self, checklist):
		checklist.add_item("primero")
		checklist.add_item("segundo")
		checklist.add_item("tercero")
		texts = [i["text"] for i in checklist.get_pending()]
		assert texts == ["primero", "segundo", "tercero"]

	def test_written_with_checkbox_format(self, checklist):
		checklist.add_item("mi item")
		assert "- [ ] mi item" in checklist._file.read_text()

	def test_updates_timestamp(self, checklist):
		checklist.add_item("algo")
		content = checklist._file.read_text()
		assert "updated:" in content


# ---------------------------------------------------------------------------
# MarkDone
# ---------------------------------------------------------------------------

class TestMarkDone:
	def test_returns_true_on_success(self, checklist):
		checklist.add_item("tarea")
		assert checklist.mark_done(1) is True

	def test_returns_false_for_index_zero(self, checklist):
		checklist.add_item("tarea")
		assert checklist.mark_done(0) is False

	def test_returns_false_for_out_of_range(self, checklist):
		checklist.add_item("tarea")
		assert checklist.mark_done(2) is False

	def test_returns_false_on_empty_list(self, checklist):
		assert checklist.mark_done(1) is False

	def test_removes_from_pending(self, checklist):
		checklist.add_item("A")
		checklist.add_item("B")
		checklist.mark_done(1)
		remaining = checklist.get_pending()
		assert len(remaining) == 1
		assert remaining[0]["text"] == "B"

	def test_moves_to_done_section(self, checklist):
		checklist.add_item("completar esto")
		checklist.mark_done(1)
		content = checklist._file.read_text()
		assert "- [x] completar esto" in content
		assert "- [ ] completar esto" not in content

	def test_done_item_lands_in_correct_section(self, checklist):
		checklist.add_item("item")
		checklist.mark_done(1)
		content = checklist._file.read_text()
		pending_idx = content.index("## Pendientes")
		done_idx = content.index("## Hechos")
		done_item_idx = content.index("- [x] item")
		assert done_item_idx > done_idx > pending_idx

	def test_mark_last_item(self, checklist):
		checklist.add_item("única")
		assert checklist.mark_done(1) is True
		assert checklist.get_pending() == []

	def test_mark_middle_item(self, checklist):
		checklist.add_item("A")
		checklist.add_item("B")
		checklist.add_item("C")
		checklist.mark_done(2)
		texts = [i["text"] for i in checklist.get_pending()]
		assert texts == ["A", "C"]

	def test_indices_recomputed_after_done(self, checklist):
		checklist.add_item("A")
		checklist.add_item("B")
		checklist.add_item("C")
		checklist.mark_done(1)
		remaining = checklist.get_pending()
		assert remaining[0]["index"] == 1
		assert remaining[1]["index"] == 2
