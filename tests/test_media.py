"""Tests for core/media.py — file-based media (películas/series) CRUD."""

import pytest


@pytest.fixture(autouse=True)
def media_file(tmp_path, monkeypatch):
	path = tmp_path / "Media.md"
	import core.media
	monkeypatch.setattr(core.media._checklist, "_file", path)
	return path


class TestAddItem:
	def test_add_to_empty_list(self, media_file):
		import core.media
		core.media.add_item("Breaking Bad")
		items = core.media.get_pending()
		assert len(items) == 1
		assert items[0]["text"] == "Breaking Bad"

	def test_add_multiple_preserves_order(self, media_file):
		import core.media
		core.media.add_item("Show A")
		core.media.add_item("Show B")
		assert [i["text"] for i in core.media.get_pending()] == ["Show A", "Show B"]

	def test_strips_whitespace(self, media_file):
		import core.media
		core.media.add_item("  La La Land  ")
		assert core.media.get_pending()[0]["text"] == "La La Land"

	def test_creates_file_when_missing(self, media_file):
		import core.media
		assert not media_file.exists()
		core.media.add_item("algo")
		assert media_file.exists()

	def test_item_written_with_checkbox_format(self, media_file):
		import core.media
		core.media.add_item("Inception")
		assert "- [ ] Inception" in media_file.read_text()

	def test_created_file_has_required_sections(self, media_file):
		import core.media
		core.media.add_item("x")
		content = media_file.read_text()
		assert "## Por Ver" in content
		assert "## Visto" in content

	def test_indexes_are_1_based(self, media_file):
		import core.media
		core.media.add_item("A")
		core.media.add_item("B")
		items = core.media.get_pending()
		assert items[0]["index"] == 1
		assert items[1]["index"] == 2


class TestGetPending:
	def test_empty_returns_empty_list(self, media_file):
		import core.media
		assert core.media.get_pending() == []

	def test_returns_all_pending(self, media_file):
		import core.media
		core.media.add_item("A")
		core.media.add_item("B")
		assert len(core.media.get_pending()) == 2

	def test_each_item_has_index_and_text(self, media_file):
		import core.media
		core.media.add_item("cosa")
		item = core.media.get_pending()[0]
		assert "index" in item and "text" in item


class TestMarkDone:
	def test_removes_from_pending(self, media_file):
		import core.media
		core.media.add_item("Show A")
		core.media.add_item("Show B")
		assert core.media.mark_done(1) is True
		remaining = core.media.get_pending()
		assert len(remaining) == 1
		assert remaining[0]["text"] == "Show B"

	def test_moves_to_visto_section(self, media_file):
		import core.media
		core.media.add_item("Inception")
		core.media.mark_done(1)
		content = media_file.read_text()
		assert "- [x] Inception" in content
		assert "- [ ] Inception" not in content

	def test_index_zero_returns_false(self, media_file):
		import core.media
		core.media.add_item("item")
		assert core.media.mark_done(0) is False

	def test_index_out_of_range_returns_false(self, media_file):
		import core.media
		core.media.add_item("item")
		assert core.media.mark_done(5) is False

	def test_empty_list_returns_false(self, media_file):
		import core.media
		assert core.media.mark_done(1) is False

	def test_mark_last_item_done(self, media_file):
		import core.media
		core.media.add_item("única")
		assert core.media.mark_done(1) is True
		assert core.media.get_pending() == []
