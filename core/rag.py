"""
core/rag.py — RAG service.

search(): embeds query, runs similarity search in ChromaDB, returns top-k chunks.
answer(): formats chunks as numbered context, calls LLM, returns answer string.
"""

import json
from pathlib import Path

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from core.embeddings import get_chroma, get_embeddings
from core.llm import get_llm
from core.logger import get_logger

log = get_logger("rag")

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
DEFAULT_TOP_K = 5


class RAGService:
	def search(
		self,
		query: str,
		top_k: int = DEFAULT_TOP_K,
		filter_tipo: str | None = None,
	) -> list[dict]:
		"""
		Embed query and run similarity search in ChromaDB.

		Returns list of dicts:
		{chunk_id, concepto, seccion, texto, fuente, score, tags, relaciones}
		"""
		log.info(f"search — query={query!r} top_k={top_k} filter_tipo={filter_tipo}")
		chroma = get_chroma()
		where = {"tipo": filter_tipo} if filter_tipo else None

		try:
			results = chroma.similarity_search_with_score(
				query,
				k=top_k,
				filter=where,
			)
		except Exception:
			log.exception("search — ChromaDB error, returning empty results")
			results = []

		chunks: list[dict] = []
		for doc, score in results:
			m = doc.metadata
			chunks.append({
				"chunk_id": m.get("chunk_id", ""),
				"concepto": m.get("concepto", ""),
				"seccion": m.get("seccion", ""),
				"texto": doc.page_content,
				"fuente": m.get("fuente", ""),
				"score": round(float(score), 4),
				"tags": json.loads(m.get("tags", "[]")),
				"relaciones": json.loads(m.get("relaciones", "[]")),
			})

		top_score = chunks[0]["score"] if chunks else "n/a"
		log.info(f"search done — results={len(chunks)} top_score={top_score}")
		return chunks

	def answer(self, query: str, chunks: list[dict]) -> tuple[str, list[str]]:
		"""
		Format chunks as numbered context blocks, call LLM, return (answer, sources).
		"""
		log.info(f"answer — query={query!r} chunks={len(chunks)}")
		if not chunks:
			log.info("answer — no chunks, returning default response")
			return (
				"No encontré información sobre esto en tus notas.",
				[],
			)

		context_blocks = "\n\n".join([
			f"[{i + 1}] Fuente: {c['fuente']} | Sección: {c['seccion']}\n{c['texto']}"
			for i, c in enumerate(chunks)
		])

		prompt_text = (PROMPTS_DIR / "rag_answer.txt").read_text()
		prompt = ChatPromptTemplate.from_messages([
			("system", prompt_text),
			("human", "CONTEXTO:\n{context}\n\nPREGUNTA: {query}"),
		])
		chain = prompt | get_llm() | StrOutputParser()

		answer_text: str = chain.invoke({
			"context": context_blocks,
			"query": query,
		})

		sources = list(dict.fromkeys(c["fuente"] for c in chunks))
		log.info(f"answer done — sources={sources}")
		return answer_text, sources
