"""
api/routers/search.py — POST /search

Embeds a query and returns top-k relevant chunks from ChromaDB.
"""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.rag import RAGService

router = APIRouter()
_service = RAGService()

TipoFilter = Literal["concepto", "journal", "proyecto", "investigacion"] | None


class SearchRequest(BaseModel):
	query: str = Field(min_length=1, max_length=2000)
	top_k: int = Field(default=5, ge=1, le=100)
	filter_tipo: TipoFilter = None


class SearchResponse(BaseModel):
	chunks: list[dict]


@router.post("/", response_model=SearchResponse)
def search(req: SearchRequest) -> SearchResponse:
	try:
		chunks = _service.search(req.query, req.top_k, req.filter_tipo)
		return SearchResponse(chunks=chunks)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
