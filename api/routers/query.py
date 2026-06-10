"""
api/routers/query.py — POST /query

Single-call RAG endpoint: embeds the query, retrieves top-k chunks, and
returns an LLM answer with citations. Chains /search → /answer internally.
"""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.rag import RAGService

router = APIRouter()
_service = RAGService()

TipoFilter = Literal["concepto", "journal", "proyecto", "investigacion"] | None


class QueryRequest(BaseModel):
	query: str = Field(min_length=1, max_length=2000)
	top_k: int = Field(default=5, ge=1, le=100)
	filter_tipo: TipoFilter = None


class QueryResponse(BaseModel):
	answer: str
	sources: list[str]
	chunks: list[dict]


@router.post("/", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
	try:
		chunks = _service.search(req.query, req.top_k, req.filter_tipo)
		answer_text, sources = _service.answer(req.query, chunks)
		return QueryResponse(answer=answer_text, sources=sources, chunks=chunks)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
