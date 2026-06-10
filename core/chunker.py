"""
core/chunker.py — Markdown chunking service.

Parses a .md file and produces a list of self-contained chunk dicts.
One chunk per ## section. Sections > MAX_CHUNK_CHARS are split at paragraphs.

Chunk text format (self-contained for retrieval):
	"Nota: {concepto}. Sección: {seccion}.\n\n{contenido}"
"""

import re
import uuid
from pathlib import Path
from typing import TypedDict

import frontmatter  # python-frontmatter

from core.classify import VALID_TIPOS

MAX_CHUNK_CHARS = 1500
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")

# Sections excluded from vectorization per note type
SKIP_SECTIONS_BY_TIPO: dict[str, set[str]] = {
	"proyecto": {"Stack / Herramientas", "Tareas"},
}


class Chunk(TypedDict):
	id: str
	tipo: str
	concepto: str
	seccion: str
	texto: str          # self-contained, prefixed with "Nota: X. Sección: Y.\n\n"
	relaciones: list[str]
	tags: list[str]
	metadata: dict
	fuente: str         # vault-relative path, e.g. "Tech/IA/Transformers.md"
	note_id: int        # filled in by caller (EmbeddingsService)


class ChunkerService:
	def chunk_file(self, file_path: Path, vault_root: Path) -> list[Chunk]:
		"""
		Parse a .md file and return one Chunk per ## section.
		file_path must be an absolute path inside vault_root.
		"""
		content = file_path.read_text(encoding="utf-8")
		meta, body = self._parse_frontmatter(content)

		vault_file = str(file_path.relative_to(vault_root))
		concepto = meta.get("title") or file_path.stem
		raw_tipo = meta.get("tipo", "")
		tipo = raw_tipo if raw_tipo in VALID_TIPOS else self._infer_tipo(meta, vault_file)
		tags = meta.get("tags", [])
		if isinstance(tags, str):
			tags = [t.strip() for t in tags.split(",")]

		chunk_metadata = {
			"vault_file": vault_file,
			"area": str(file_path.parent.relative_to(vault_root)),
			"created": meta.get("created", ""),
			"source": meta.get("source", ""),
		}

		sections = self._split_on_headers(body)
		chunks: list[Chunk] = []

		skip_sections = SKIP_SECTIONS_BY_TIPO.get(tipo, set())

		for header, section_body in sections:
			section_body = section_body.strip()
			if not section_body:
				continue
			if header in skip_sections:
				continue

			# Extract WikiLinks from this section
			relaciones = self._extract_wikilinks(section_body)

			# Split large sections at paragraph boundaries
			sub_texts = self._split_large_section(section_body)

			for i, sub_text in enumerate(sub_texts):
				seccion_label = header if len(sub_texts) == 1 else f"{header} ({i + 1})"
				self_contained = (
					f"Nota: {concepto}. Sección: {seccion_label}.\n\n{sub_text.strip()}"
				)
				chunks.append(Chunk(
					id=str(uuid.uuid4()),
					tipo=tipo,
					concepto=concepto,
					seccion=seccion_label,
					texto=self_contained,
					relaciones=relaciones,
					tags=tags,
					metadata=chunk_metadata,
					fuente=vault_file,
					note_id=0,  # filled in by caller
				))

		return chunks

	# ------------------------------------------------------------------

	def _parse_frontmatter(self, content: str) -> tuple[dict, str]:
		"""Return (metadata_dict, body_text) using python-frontmatter."""
		post = frontmatter.loads(content)
		return dict(post.metadata), post.content

	def _split_on_headers(self, body: str) -> list[tuple[str, str]]:
		"""
		Split body on ## headers. Returns list of (header_text, section_body).
		Content before the first ## is returned as ("Introducción", content).
		"""
		pattern = re.compile(r"^#{1,2}\s+(.+)$", re.MULTILINE)
		matches = list(pattern.finditer(body))

		if not matches:
			return [("Introducción", body)]

		sections: list[tuple[str, str]] = []

		# Content before first header
		pre = body[: matches[0].start()].strip()
		if pre:
			sections.append(("Introducción", pre))

		for i, match in enumerate(matches):
			header = match.group(1).strip()
			start = match.end()
			end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
			section_body = body[start:end]
			sections.append((header, section_body))

		return sections

	def _extract_wikilinks(self, text: str) -> list[str]:
		"""Return unique WikiLink targets from text."""
		return list(dict.fromkeys(WIKILINK_RE.findall(text)))

	def _split_large_section(self, text: str) -> list[str]:
		"""Split text at double-newline boundaries if > MAX_CHUNK_CHARS."""
		if len(text) <= MAX_CHUNK_CHARS:
			return [text]

		paragraphs = re.split(r"\n\n+", text)
		parts: list[str] = []
		current = ""

		for para in paragraphs:
			if current and len(current) + len(para) + 2 > MAX_CHUNK_CHARS:
				parts.append(current.strip())
				current = para
			else:
				current = (current + "\n\n" + para) if current else para

		if current.strip():
			parts.append(current.strip())

		return parts or [text]

	def _infer_tipo(self, meta: dict, vault_file: str) -> str:
		"""Fallback tipo inference when frontmatter has no 'tipo' field."""
		if "journal" in vault_file.lower():
			return "journal"
		if meta.get("status"):
			return "proyecto"
		return "concepto"
