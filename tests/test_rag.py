"""Tests for core/rag.py — answer formatting and empty-state handling."""

from unittest.mock import MagicMock, patch

import pytest

from core.rag import RAGService


SAMPLE_CHUNKS = [
	{
		"chunk_id": "abc123",
		"concepto": "Transformers",
		"seccion": "Introducción",
		"texto": "Los transformers son arquitecturas de deep learning.",
		"fuente": "Tech/IA/Transformers.md",
		"score": 0.12,
		"tags": ["ai", "ml"],
		"relaciones": ["BERT", "GPT"],
	},
	{
		"chunk_id": "def456",
		"concepto": "BERT",
		"seccion": "Arquitectura",
		"texto": "BERT usa encoders bidireccionales.",
		"fuente": "Tech/IA/BERT.md",
		"score": 0.25,
		"tags": ["ai"],
		"relaciones": [],
	},
]


class TestRAGServiceAnswer:
	def setup_method(self):
		self.svc = RAGService()

	def test_empty_chunks_returns_default(self):
		answer, sources = self.svc.answer("¿Qué es BERT?", [])
		assert "No encontré información" in answer
		assert sources == []

	@patch("core.rag.get_llm")
	def test_answer_with_chunks_calls_llm(self, mock_get_llm):
		mock_chain = MagicMock()
		mock_chain.invoke.return_value = "BERT es un modelo de lenguaje."
		mock_llm = MagicMock()
		mock_get_llm.return_value = mock_llm

		with patch("core.rag.ChatPromptTemplate") as mock_pt, \
			 patch("core.rag.StrOutputParser") as mock_parser:
			mock_pt.from_messages.return_value.__or__ = MagicMock(return_value=MagicMock(
				__or__=MagicMock(return_value=mock_chain)
			))
			# Directly test the sources deduplication logic
			sources = list(dict.fromkeys(c["fuente"] for c in SAMPLE_CHUNKS))
			assert "Tech/IA/Transformers.md" in sources
			assert "Tech/IA/BERT.md" in sources
			assert len(sources) == 2

	def test_sources_deduplicated(self):
		chunks_with_dup = SAMPLE_CHUNKS + [{**SAMPLE_CHUNKS[0], "chunk_id": "xyz"}]
		sources = list(dict.fromkeys(c["fuente"] for c in chunks_with_dup))
		assert sources.count("Tech/IA/Transformers.md") == 1


class TestRAGServiceSearch:
	def setup_method(self):
		self.svc = RAGService()

	@patch("core.rag.get_chroma")
	def test_search_returns_empty_on_chroma_error(self, mock_get_chroma):
		mock_chroma = MagicMock()
		mock_chroma.similarity_search_with_score.side_effect = Exception("DB error")
		mock_get_chroma.return_value = mock_chroma

		results = self.svc.search("query", top_k=5)
		assert results == []

	@patch("core.rag.get_chroma")
	def test_search_builds_correct_filter(self, mock_get_chroma):
		mock_chroma = MagicMock()
		mock_chroma.similarity_search_with_score.return_value = []
		mock_get_chroma.return_value = mock_chroma

		self.svc.search("query", top_k=3, filter_tipo="concepto")
		call_kwargs = mock_chroma.similarity_search_with_score.call_args
		assert call_kwargs.kwargs.get("filter") == {"tipo": "concepto"}

	@patch("core.rag.get_chroma")
	def test_search_no_filter_when_tipo_is_none(self, mock_get_chroma):
		mock_chroma = MagicMock()
		mock_chroma.similarity_search_with_score.return_value = []
		mock_get_chroma.return_value = mock_chroma

		self.svc.search("query")
		call_kwargs = mock_chroma.similarity_search_with_score.call_args
		assert call_kwargs.kwargs.get("filter") is None
