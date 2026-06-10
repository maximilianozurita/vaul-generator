"""Tests for core/chunker.py — chunking logic."""

import textwrap
from pathlib import Path

import pytest

from core.chunker import ChunkerService, MAX_CHUNK_CHARS


VAULT_ROOT = Path("/tmp/vault_test")


def make_md_file(tmp_path: Path, content: str, name: str = "nota.md") -> Path:
	f = tmp_path / name
	f.write_text(content, encoding="utf-8")
	return f


class TestChunkerService:
	def setup_method(self):
		self.svc = ChunkerService()

	def test_single_section(self, tmp_path):
		content = textwrap.dedent("""\
			---
			tipo: concepto
			tags: [ai, ml]
			---
			## Introducción
			Este es el contenido de la sección.
		""")
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert len(chunks) >= 1
		assert chunks[0]["tipo"] == "concepto"
		assert chunks[0]["tags"] == ["ai", "ml"]
		assert "Nota:" in chunks[0]["texto"]
		assert "Sección:" in chunks[0]["texto"]

	def test_multiple_sections_produce_multiple_chunks(self, tmp_path):
		content = textwrap.dedent("""\
			---
			tipo: concepto
			---
			## Primera sección
			Contenido uno.

			## Segunda sección
			Contenido dos.
		""")
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert len(chunks) == 2
		secciones = [c["seccion"] for c in chunks]
		assert "Primera sección" in secciones
		assert "Segunda sección" in secciones

	def test_empty_section_skipped(self, tmp_path):
		content = textwrap.dedent("""\
			---
			tipo: concepto
			---
			## Sección vacía

			## Sección con contenido
			Hay texto aquí.
		""")
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert all(c["seccion"] != "Sección vacía" for c in chunks)
		assert len(chunks) == 1

	def test_large_section_split_at_paragraphs(self, tmp_path):
		paragraph = "Texto de relleno. " * 30  # ~540 chars per paragraph
		content = textwrap.dedent(f"""\
			---
			tipo: concepto
			---
			## Gran sección
			{paragraph}

			{paragraph}

			{paragraph}
		""")
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		# At least 2 chunks since total > MAX_CHUNK_CHARS
		assert len(chunks) >= 2
		for c in chunks:
			assert len(c["texto"]) <= MAX_CHUNK_CHARS + 200  # header prefix adds ~50 chars

	def test_wikilinks_extracted(self, tmp_path):
		content = textwrap.dedent("""\
			---
			tipo: concepto
			---
			## Relaciones
			Este concepto está relacionado con [[Transformers]] y [[BERT|BERT model]].
		""")
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert len(chunks) == 1
		relaciones = chunks[0]["relaciones"]
		assert "Transformers" in relaciones
		assert "BERT" in relaciones

	def test_fuente_is_vault_relative_path(self, tmp_path):
		subdir = tmp_path / "Tech" / "IA"
		subdir.mkdir(parents=True)
		content = "---\ntipo: concepto\n---\n## Sec\nTexto."
		f = subdir / "Transformers.md"
		f.write_text(content, encoding="utf-8")
		chunks = self.svc.chunk_file(f, tmp_path)
		assert chunks[0]["fuente"] == "Tech/IA/Transformers.md"

	def test_no_frontmatter_infers_concepto(self, tmp_path):
		content = "## Sección\nSin frontmatter."
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert chunks[0]["tipo"] == "concepto"

	def test_journal_tipo_inferred_from_path(self, tmp_path):
		journal_dir = tmp_path / "journal"
		journal_dir.mkdir()
		content = "## Entrada\nHoy fue un buen día."
		f = journal_dir / "2024-01-01.md"
		f.write_text(content, encoding="utf-8")
		chunks = self.svc.chunk_file(f, tmp_path)
		assert chunks[0]["tipo"] == "journal"

	def test_concepto_name_falls_back_to_stem(self, tmp_path):
		content = "---\ntipo: concepto\n---\n## Sec\nTexto."
		f = make_md_file(tmp_path, content, name="Mi_Concepto.md")
		chunks = self.svc.chunk_file(f, tmp_path)
		assert chunks[0]["concepto"] == "Mi_Concepto"

	def test_note_id_defaults_to_zero(self, tmp_path):
		content = "---\ntipo: concepto\n---\n## Sec\nTexto."
		f = make_md_file(tmp_path, content)
		chunks = self.svc.chunk_file(f, tmp_path)
		assert chunks[0]["note_id"] == 0
