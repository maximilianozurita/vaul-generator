"""Tests for core/frontmatter.py — YAML frontmatter parsing."""

from core.frontmatter import extract_frontmatter_tags, has_frontmatter


class TestHasFrontmatter:
	def test_with_frontmatter(self):
		assert has_frontmatter("---\ntipo: concepto\n---\nbody")

	def test_without_frontmatter(self):
		assert not has_frontmatter("# Title\nbody")

	def test_empty_string(self):
		assert not has_frontmatter("")


class TestExtractFrontmatterTags:
	def test_inline_tags(self):
		content = "---\ntags: [ai, ml, python]\n---\nbody"
		assert extract_frontmatter_tags(content) == ["ai", "ml", "python"]

	def test_block_tags(self):
		content = "---\ntags:\n  - ai\n  - ml\n---\nbody"
		tags = extract_frontmatter_tags(content)
		assert "ai" in tags
		assert "ml" in tags

	def test_quoted_inline_tags(self):
		content = '---\ntags: ["ai", "ml"]\n---\nbody'
		assert extract_frontmatter_tags(content) == ["ai", "ml"]

	def test_no_tags_field(self):
		content = "---\ntipo: concepto\n---\nbody"
		assert extract_frontmatter_tags(content) == []

	def test_no_frontmatter(self):
		assert extract_frontmatter_tags("just a body") == []

	def test_empty_tags_list(self):
		content = "---\ntags: []\n---\nbody"
		assert extract_frontmatter_tags(content) == []
