"""Tests for core/md_generator.py — pure helper functions."""

import pytest
from pathlib import Path

from core.md_generator import _strip_fences, _normalize, MDGeneratorService


# ---------------------------------------------------------------------------
# _strip_fences
# ---------------------------------------------------------------------------

class TestStripFences:
	def test_no_fences_unchanged(self):
		text = "---\ntipo: concepto\n---\n\n# Nota\nContenido."
		assert _strip_fences(text) == text

	def test_strips_markdown_code_fence(self):
		text = "```markdown\n---\ntipo: concepto\n---\n\n# Nota\n```"
		result = _strip_fences(text)
		assert result.startswith("---")
		assert "```" not in result

	def test_strips_plain_code_fence(self):
		text = "```\n---\ntipo: concepto\n---\n```"
		result = _strip_fences(text)
		assert "```" not in result

	def test_strips_llm_preamble_before_frontmatter(self):
		text = "Aquí está la nota:\n---\ntipo: concepto\n---\n\n# Nota"
		result = _strip_fences(text)
		assert result.startswith("---")

	def test_strips_surrounding_whitespace(self):
		text = "  \n---\ntipo: concepto\n---\n"
		result = _strip_fences(text)
		assert not result.startswith(" ")

	def test_empty_string_returns_empty(self):
		assert _strip_fences("") == ""


# ---------------------------------------------------------------------------
# _normalize
# ---------------------------------------------------------------------------

class TestNormalize:
	def test_lowercases(self):
		assert _normalize("TRANSFORMERS") == "transformers"

	def test_strips_surrounding_whitespace(self):
		assert _normalize("  hola  ") == "hola"

	def test_collapses_internal_spaces(self):
		assert _normalize("dos  espacios") == "dos espacios"

	def test_mixed_case_and_spaces(self):
		assert _normalize("  Mi  Nota  ") == "mi nota"

	def test_already_normalized(self):
		assert _normalize("nota simple") == "nota simple"


# ---------------------------------------------------------------------------
# MDGeneratorService._get_note_path
# ---------------------------------------------------------------------------

class TestGetNotePath:
	def setup_method(self):
		self.svc = MDGeneratorService.__new__(MDGeneratorService)

	def _path(self, tipo, nombre, area="Tech/IA", append=False):
		from core.md_generator import REVIEW_PATH
		return self.svc._get_note_path(tipo, nombre, area, append=append)

	def test_concepto_uses_area(self):
		p = self._path("concepto", "Transformers", area="Tech/IA")
		assert p.name == "Transformers.md"
		assert "Tech/IA" in str(p)

	def test_journal_uses_journal_subdir(self):
		p = self._path("journal", "2025_01_15")
		assert "journal" in str(p)
		assert p.name == "2025_01_15.md"

	def test_investigacion_uses_investigacion_subdir(self):
		p = self._path("investigacion", "Quantum_Computing")
		assert "Investigacion" in str(p)
		assert p.name == "Quantum_Computing.md"

	def test_proyecto_uses_proyectos_subdir(self):
		p = self._path("proyecto", "PKM_System")
		assert "Proyectos" in str(p)
		assert p.name == "PKM_System.md"

	def test_append_adds_suffix(self):
		p = self._path("concepto", "Transformers", append=True)
		assert p.name == "Transformers_append.md"

	def test_journal_append(self):
		p = self._path("journal", "2025_01_15", append=True)
		assert p.name == "2025_01_15_append.md"

	def test_no_append_by_default(self):
		p = self._path("concepto", "Nota")
		assert "_append" not in p.name
