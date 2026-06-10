"""
core/embeddings.py — Embeddings service.

Wraps HuggingFace embeddings + ChromaDB.
Model and Chroma client are cached (lru_cache) — loaded once per process,
which is why all scripts run inside a single FastAPI process.

Collection: pkm_chunks (separate from obsidian-chatbot's collection).
"""

import json
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from core import db
from core.config import settings
from core.logger import get_logger

log = get_logger("embeddings")

CHROMA_DIR = settings.CHROMA_DB_PATH
COLLECTION_NAME = "pkm_chunks"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
	"""Cached — model loads once per process lifetime."""
	return HuggingFaceEmbeddings(
		model_name=EMBEDDING_MODEL,
		encode_kwargs={"normalize_embeddings": True},
	)


@lru_cache(maxsize=1)
def get_chroma() -> Chroma:
	"""Cached Chroma client."""
	CHROMA_DIR.mkdir(parents=True, exist_ok=True)
	return Chroma(
		collection_name=COLLECTION_NAME,
		embedding_function=get_embeddings(),
		persist_directory=str(CHROMA_DIR),
	)


class EmbeddingsService:
	def embed_chunks(self, chunks: list[dict], note_id: int) -> int:
		"""
		Embed a list of chunks and upsert into ChromaDB + SQLite.

		- Deletes existing chunks for the same vault_file first (idempotent).
		- Returns count of embedded chunks.
		"""
		if not chunks:
			return 0

		vault_file = chunks[0]["fuente"]
		log.info(f"embed start — vault_file={vault_file} chunks={len(chunks)} note_id={note_id}")

		# Remove existing embeddings for this file (re-embed support)
		self.delete_by_file(vault_file)

		documents: list[Document] = []
		ids: list[str] = []

		for chunk in chunks:
			chunk["note_id"] = note_id
			doc = Document(
				page_content=chunk["texto"],
				metadata={
					"chunk_id": chunk["id"],
					"tipo": chunk["tipo"],
					"concepto": chunk["concepto"],
					"seccion": chunk["seccion"],
					"fuente": chunk["fuente"],
					"tags": json.dumps(chunk.get("tags", []), ensure_ascii=False),
					"relaciones": json.dumps(chunk.get("relaciones", []), ensure_ascii=False),
				},
			)
			documents.append(doc)
			ids.append(chunk["id"])

		get_chroma().add_documents(documents=documents, ids=ids)

		# Persist to SQLite for auditability
		for chunk in chunks:
			db.insert_chunk(chunk)
			db.mark_chunk_embedded(chunk["id"])

		log.info(f"embed done — vault_file={vault_file} embedded={len(chunks)}")
		return len(chunks)

	def delete_by_file(self, vault_file: str) -> int:
		"""
		Delete all ChromaDB docs and SQLite chunks for a vault file.
		Returns count of ChromaDB docs deleted.
		"""
		chroma = get_chroma()
		try:
			existing = chroma.get(where={"fuente": vault_file})
			if existing and existing.get("ids"):
				count = len(existing["ids"])
				chroma.delete(ids=existing["ids"])
				db.delete_chunks_by_file(vault_file)
				log.info(f"delete_by_file — vault_file={vault_file} removed={count}")
				return count
		except Exception:
			log.exception(f"delete_by_file — ChromaDB error for vault_file={vault_file}")
		return 0
