"""
core/md_generator.py — Markdown note generation service.

Takes a ClassifyResult and generates a structured .md file.
Writes the file to /review/{area}/{nombre}.md.

Before generating a new note, checks for similar existing content:
1. In /review (same-batch duplicates not yet in vault)
2. In the vault via RAG similarity search

If a match is found above SIMILARITY_THRESHOLD, generates an append patch
instead of a new note, written to /review as {nombre}_append.md.
"""

import json
import re
from pathlib import Path

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from core.classify import ClassifyResult
from core.config import settings
from core.db import insert_note
from core.frontmatter import extract_frontmatter_tags, has_frontmatter
from core.llm import get_llm
from core.logger import get_logger

log = get_logger("pipeline")

VAULT_PATH = settings.VAULT_PATH
REVIEW_PATH = settings.REVIEW_PATH
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

RELATED_CONTEXT_CHARS = 500    # chars to load per related note
MAX_EXISTING_CONTENT_CHARS = 2000  # chars of existing note passed to append prompt
MAX_RELATED_NOTES = 5          # max related notes to include as context
# RAG similarity threshold: ChromaDB with normalize_embeddings=True uses L2
# distance where lower = more similar. 0.5 captures strong conceptual overlap.
SIMILARITY_THRESHOLD = 0.5


class MDGeneratorService:
	def __init__(self) -> None:
		self._prompts: dict[str, str] = {
			t: (PROMPTS_DIR / f"generate_{t}.txt").read_text()
			for t in ("concepto", "journal", "proyecto", "investigacion")
		}
		self._append_prompt = (PROMPTS_DIR / "generate_append.txt").read_text()

	def generate(self, classify_result: ClassifyResult, inbox_id: int) -> tuple[str, Path, int, str, str | None]:
		"""
		Generate a .md note from a ClassifyResult.

		Returns:
			(md_content, review_file_path, note_id, action, existing_path)

		action is "created" or "appended".
		existing_path is set when action == "appended".

		The file is written to REVIEW_PATH/{area}/{nombre}.md (new note)
		or REVIEW_PATH/{area}/{nombre}_append.md (append patch).
		A row is inserted in the notes table.
		"""
		tipo = classify_result["tipo"]
		nombre = classify_result["nombre"]
		area = classify_result["area"]

		log.info(f"generate start — tipo={tipo} nombre={nombre!r} area={area!r} inbox_id={inbox_id}")

		# --- Check for existing similar content ---
		existing_path, existing_content = self._find_similar(classify_result)

		if existing_path and existing_content:
			log.info(f"duplicate found — existing={existing_path}")
			# For investigacion: if a similar note already exists, skip generation
			# and point the user to it instead of creating a redundant patch.
			if tipo == "investigacion":
				note_id = insert_note(
					inbox_id=inbox_id,
					tipo=tipo,
					nombre=nombre,
					review_path=str(existing_path),
					metadata={
						"area": area,
						"tags": classify_result.get("tags", []),
						"related": classify_result.get("related", []),
						"resumen": classify_result.get("resumen", ""),
						"skipped_existing": str(existing_path),
					},
				)
				log.info(f"generate done — action=exists path={existing_path}")
				return existing_content, existing_path, note_id, "exists", str(existing_path)

			return self._generate_append(classify_result, inbox_id, existing_path, existing_content)

		# --- No match: generate new note ---
		related_context = self._load_related_context(classify_result.get("related", []))
		prompt_text = self._prompts[tipo]

		prompt = ChatPromptTemplate.from_messages([
			("system", prompt_text),
			("human", (
				"CLASIFICACIÓN:\n{classify_json}\n\n"
				"NOTAS RELACIONADAS EXISTENTES (para contexto):\n{related_context}\n\n"
				"Generá la nota ahora."
			)),
		])
		chain = prompt | get_llm() | StrOutputParser()

		md_content: str = chain.invoke({
			"classify_json": json.dumps(
				{k: v for k, v in classify_result.items() if k != "raw_input"},
				ensure_ascii=False,
				indent=2,
			),
			"related_context": related_context or "(sin notas relacionadas encontradas)",
		})

		md_content = _strip_fences(md_content)

		if not has_frontmatter(md_content):
			raise ValueError(
				f"LLM output missing YAML frontmatter for {nombre}. "
				f"First 100 chars: {md_content[:100]!r}"
			)

		output_path = self._get_note_path(tipo, nombre, area)
		output_path.parent.mkdir(parents=True, exist_ok=True)
		output_path.write_text(md_content, encoding="utf-8")

		note_id = insert_note(
			inbox_id=inbox_id,
			tipo=tipo,
			nombre=nombre,
			review_path=str(output_path),
			metadata={
				"area": area,
				"tags": classify_result.get("tags", []),
				"related": classify_result.get("related", []),
				"resumen": classify_result.get("resumen", ""),
			},
		)

		log.info(f"generate done — action=created note_id={note_id} path={output_path}")
		return md_content, output_path, note_id, "created", None

	def _generate_append(
		self,
		classify_result: ClassifyResult,
		inbox_id: int,
		existing_path: Path,
		existing_content: str,
	) -> tuple[str, Path, int, str, str]:
		"""Generate an append patch for an existing note."""
		tipo = classify_result["tipo"]
		nombre = classify_result["nombre"]
		area = classify_result["area"]

		prompt = ChatPromptTemplate.from_messages([
			("system", self._append_prompt),
			("human", (
				"NOTA EXISTENTE:\n{existing_content}\n\n"
				"NUEVA INFORMACIÓN A INCORPORAR:\n{classify_json}\n\n"
				"Texto original: {raw_input}\n\n"
				"Generá solo el contenido nuevo."
			)),
		])
		chain = prompt | get_llm() | StrOutputParser()

		append_content: str = chain.invoke({
			"existing_content": existing_content[:MAX_EXISTING_CONTENT_CHARS],
			"classify_json": json.dumps(
				{k: v for k, v in classify_result.items() if k != "raw_input"},
				ensure_ascii=False,
				indent=2,
			),
			"raw_input": classify_result.get("raw_input", ""),
		})

		append_content = _strip_fences(append_content)

		output_path = self._get_note_path(tipo, nombre, area, append=True)
		output_path.parent.mkdir(parents=True, exist_ok=True)
		output_path.write_text(append_content, encoding="utf-8")

		note_id = insert_note(
			inbox_id=inbox_id,
			tipo=tipo,
			nombre=nombre,
			review_path=str(output_path),
			metadata={
				"area": area,
				"tags": classify_result.get("tags", []),
				"related": classify_result.get("related", []),
				"resumen": classify_result.get("resumen", ""),
				"append_target": str(existing_path),
			},
		)

		log.info(f"generate done — action=appended note_id={note_id} target={existing_path}")
		return append_content, output_path, note_id, "appended", str(existing_path)

	def _find_similar(
		self, classify_result: ClassifyResult
	) -> tuple[Path | None, str | None]:
		"""
		Look for existing similar content in review/ and vault.

		Returns (path, content) of the best match, or (None, None).
		Checks review/ first (same-batch duplicates), then vault via RAG.
		"""
		nombre = classify_result["nombre"]
		tags = set(classify_result.get("tags", []))

		# 1. Check review/ for same-batch duplicates
		review_match = self._find_similar_in_review(nombre, tags)
		if review_match:
			try:
				return review_match, review_match.read_text(encoding="utf-8")
			except OSError:
				pass

		# 2. Check vault via RAG
		resumen = classify_result.get("resumen", "")
		tipo = classify_result.get("tipo")
		if resumen:
			vault_match = self._find_similar_in_vault(resumen, tipo)
			if vault_match:
				try:
					candidates = list(VAULT_PATH.rglob(f"{vault_match}.md"))
					if candidates:
						content = candidates[0].read_text(encoding="utf-8")
						return candidates[0], content
				except OSError:
					pass

		return None, None

	def _find_similar_in_review(self, nombre: str, tags: set[str]) -> Path | None:
		"""
		Scan review/ for a note with the same nombre or significant tag overlap.
		Skips _append files (those are already patch files).
		"""
		if not REVIEW_PATH.exists():
			return None

		nombre_norm = _normalize(nombre)

		for md_file in REVIEW_PATH.rglob("*.md"):
			# Skip append patches
			if md_file.stem.endswith("_append"):
				continue

			# Match by normalized filename
			if _normalize(md_file.stem) == nombre_norm:
				return md_file

			# Match by frontmatter tags (≥2 tags in common)
			if tags:
				try:
					content = md_file.read_text(encoding="utf-8")
					file_tags = set(extract_frontmatter_tags(content))
					if len(tags & file_tags) >= 2:
						return md_file
				except OSError:
					continue

		return None

	def _find_similar_in_vault(self, resumen: str, tipo: str | None = None) -> str | None:
		"""
		Query ChromaDB with the resumen. Returns the concepto (note name)
		of the best match if its score is below SIMILARITY_THRESHOLD, else None.
		Filters by tipo so a proyecto never matches a journal note.
		"""
		try:
			from core.rag import RAGService
			rag = RAGService()
			chunks = rag.search(resumen, top_k=1, filter_tipo=tipo)
			if chunks and chunks[0]["score"] <= SIMILARITY_THRESHOLD:
				return chunks[0]["concepto"]
		except Exception:
			log.exception("_find_similar_in_vault — RAG search error, skipping dedup check")
		return None

	def _get_note_path(self, tipo: str, nombre: str, area: str, *, append: bool = False) -> Path:
		stem = f"{nombre}_append" if append else nombre
		if tipo == "journal":
			return REVIEW_PATH / "journal" / f"{stem}.md"
		if tipo == "investigacion":
			return REVIEW_PATH / "Investigacion" / f"{stem}.md"
		if tipo == "proyecto":
			return REVIEW_PATH / "Proyectos" / f"{stem}.md"
		return REVIEW_PATH / area / f"{stem}.md"

	def _load_related_context(self, related: list[str]) -> str:
		"""
		For each WikiLink target in related, find the .md in VAULT_PATH
		and return its first RELATED_CONTEXT_CHARS characters.
		"""
		parts: list[str] = []
		for name in related[:MAX_RELATED_NOTES]:
			candidates = list(VAULT_PATH.rglob(f"{name}.md"))
			if not candidates:
				continue
			try:
				content = candidates[0].read_text(encoding="utf-8")
				parts.append(f"### [[{name}]]\n{content[:RELATED_CONTEXT_CHARS]}\n")
			except OSError:
				continue
		return "\n".join(parts)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_fences(text: str) -> str:
	text = text.strip()
	if text.startswith("```"):
		lines = text.split("\n")
		text = "\n".join(lines[1:-1]).strip()
	# Strip any preamble the LLM added before the YAML frontmatter
	if not text.startswith("---"):
		idx = text.find("\n---\n")
		if idx >= 0:
			text = text[idx + 1:]
	return text


def _normalize(name: str) -> str:
	"""Lowercase, remove accents approximation, collapse spaces."""
	return re.sub(r"\s+", " ", name.lower().strip())


